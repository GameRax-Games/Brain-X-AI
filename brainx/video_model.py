"""Experimental text-conditioned 3D diffusion model initialized from scratch.

Tiny research architecture that predicts noise in short low-resolution RGB
clips. Useful output requires a large prompt/video dataset and GPU training.
"""
from __future__ import annotations

import math
import torch
from torch import nn
from torch.nn import functional as F

from .tokenizer import VOCAB_SIZE, PAD_ID


def timestep_embedding(timesteps: torch.Tensor, dim: int) -> torch.Tensor:
    half = dim // 2
    frequencies = torch.exp(
        -math.log(10000) * torch.arange(half, device=timesteps.device).float() / max(half - 1, 1)
    )
    angles = timesteps.float()[:, None] * frequencies[None, :]
    embedding = torch.cat((torch.sin(angles), torch.cos(angles)), dim=-1)
    return F.pad(embedding, (0, 1)) if dim % 2 else embedding


class ConditionEncoder(nn.Module):
    def __init__(self, vocab_size: int = VOCAB_SIZE, dim: int = 256):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, dim, padding_idx=PAD_ID)
        self.proj = nn.Sequential(nn.Linear(dim, dim), nn.SiLU(), nn.Linear(dim, dim))

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        mask = (tokens != PAD_ID).float().unsqueeze(-1)
        pooled = (self.embedding(tokens) * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1.0)
        return self.proj(pooled)


class ResBlock3D(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, cond_dim: int):
        super().__init__()
        groups_in, groups_out = min(8, in_channels), min(8, out_channels)
        while in_channels % groups_in:
            groups_in -= 1
        while out_channels % groups_out:
            groups_out -= 1
        self.norm1 = nn.GroupNorm(groups_in, in_channels)
        self.conv1 = nn.Conv3d(in_channels, out_channels, 3, padding=1)
        self.norm2 = nn.GroupNorm(groups_out, out_channels)
        self.cond = nn.Linear(cond_dim, out_channels * 2)
        self.conv2 = nn.Conv3d(out_channels, out_channels, 3, padding=1)
        self.skip = nn.Conv3d(in_channels, out_channels, 1) if in_channels != out_channels else nn.Identity()

    def forward(self, x: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        y = self.conv1(F.silu(self.norm1(x)))
        scale, shift = self.cond(cond).chunk(2, dim=-1)
        y = self.norm2(y)
        y = y * (1 + scale[:, :, None, None, None]) + shift[:, :, None, None, None]
        y = self.conv2(F.silu(y))
        return (y + self.skip(x)) / math.sqrt(2.0)


class BrainXVideoDiffusion(nn.Module):
    def __init__(self, channels: int = 3, base: int = 48, cond_dim: int = 256):
        super().__init__()
        self.text = ConditionEncoder(dim=cond_dim)
        self.time = nn.Sequential(nn.Linear(cond_dim, cond_dim * 2), nn.SiLU(),
                                  nn.Linear(cond_dim * 2, cond_dim))
        self.input = nn.Conv3d(channels, base, 3, padding=1)
        self.enc = ResBlock3D(base, base, cond_dim)
        self.down = nn.Conv3d(base, base * 2, 4, stride=2, padding=1)
        self.mid = ResBlock3D(base * 2, base * 2, cond_dim)
        self.up = ResBlock3D(base * 3, base, cond_dim)
        self.output_norm = nn.GroupNorm(8, base)
        self.output = nn.Conv3d(base, channels, 3, padding=1)

    def forward(self, noisy_video: torch.Tensor, timesteps: torch.Tensor,
                text_tokens: torch.Tensor) -> torch.Tensor:
        cond = self.text(text_tokens) + self.time(timestep_embedding(timesteps, 256))
        skip = self.enc(self.input(noisy_video), cond)
        hidden = self.mid(self.down(skip), cond)
        hidden = F.interpolate(hidden, size=skip.shape[-3:], mode="trilinear", align_corners=False)
        hidden = self.up(torch.cat((hidden, skip), dim=1), cond)
        return self.output(F.silu(self.output_norm(hidden)))


def cosine_beta_schedule(steps: int = 1000, device: torch.device | None = None):
    x = torch.linspace(0, steps, steps + 1, device=device)
    alpha_bar = torch.cos(((x / steps) + 0.008) / 1.008 * math.pi / 2) ** 2
    alpha_bar = alpha_bar / alpha_bar[0]
    return (1 - alpha_bar[1:] / alpha_bar[:-1]).clamp(1e-5, 0.999)


@torch.no_grad()
def sample_video(model: BrainXVideoDiffusion, text_tokens: torch.Tensor,
                 *, frames: int = 8, height: int = 32, width: int = 32,
                 steps: int = 100, device: torch.device | None = None):
    device = device or next(model.parameters()).device
    model.eval()
    betas = cosine_beta_schedule(1000, device)
    alpha_bar = torch.cumprod(1 - betas, dim=0)
    x = torch.randn(1, 3, frames, height, width, device=device)
    indices = torch.linspace(999, 0, steps, device=device).long().unique_consecutive()
    for position, current in enumerate(indices):
        t = torch.full((1,), int(current), device=device, dtype=torch.long)
        predicted_noise = model(x, t, text_tokens)
        a_bar = alpha_bar[current]
        x0 = (x - torch.sqrt(1 - a_bar) * predicted_noise) / torch.sqrt(a_bar)
        if position == len(indices) - 1:
            x = x0
        else:
            previous_bar = alpha_bar[indices[position + 1]]
            x = torch.sqrt(previous_bar) * x0 + torch.sqrt(1 - previous_bar) * predicted_noise
    return x.clamp(-1, 1)
