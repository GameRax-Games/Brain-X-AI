import torch

from brainx.model import BrainXConfig, BrainXLanguageModel
from brainx.tokenizer import ByteTokenizer, VOCAB_SIZE
from brainx.video_model import BrainXVideoDiffusion


def test_byte_tokenizer_round_trip_english_and_urdu():
    text = "Brain-X AI — السلام علیکم"
    tokenizer = ByteTokenizer()
    assert tokenizer.decode(tokenizer.encode(text)) == text


def test_language_model_forward_and_backward():
    config = BrainXConfig(block_size=32, d_model=64, n_heads=4, n_layers=2, dropout=0.0)
    model = BrainXLanguageModel(config)
    ids = torch.randint(0, VOCAB_SIZE, (2, 24))
    logits, loss = model(ids, ids)
    assert logits.shape == (2, 24, VOCAB_SIZE)
    assert torch.isfinite(loss)
    loss.backward()
    assert any(parameter.grad is not None for parameter in model.parameters())


def test_video_model_output_shape():
    model = BrainXVideoDiffusion(base=16)
    video = torch.randn(1, 3, 8, 32, 32)
    timesteps = torch.tensor([25])
    tokens = torch.randint(0, VOCAB_SIZE, (1, 40))
    output = model(video, timesteps, tokens)
    assert output.shape == video.shape
    assert torch.isfinite(output).all()
