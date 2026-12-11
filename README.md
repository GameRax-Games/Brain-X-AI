# Brain-X AI

A personal AI assistant built on Cloudflare Workers AI and Supabase.

## Current MVP

- Chat assistant powered by Cloudflare Workers AI (`@cf/zai-org/glm-4.7-flash`).
- Step-by-step maths and science explanations, with a safe arithmetic calculator tool.
- English, Urdu, and Roman Urdu conversation instructions.
- Supabase email/password authentication.
- User-isolated conversation and message history using Row Level Security (RLS).
- Voice input and spoken assistant replies through browser speech APIs where supported.
- Video Studio integration for Cloudflare Workers AI's Runway Gen-4.5 model. Video generation asks for confirmation before using a paid model.

## Architecture

- `worker.js`: Cloudflare Worker, API routes, assistant orchestration, and safe calculator tool.
- `index.html`: responsive browser interface, sign-in, chat history, voice input/output, and Video Studio.
- Supabase Auth: user accounts and sessions.
- Supabase Postgres: `conversations`, `messages`, and `video_jobs`.
- Cloudflare Workers AI: text generation and optional video model access.

## Configuration

The Worker requires one binding: `AI` (Workers AI). The browser app uses the Supabase project URL and publishable key; the Worker verifies the signed-in user's access token against Supabase Auth.

Never add Supabase service-role keys, database passwords, or provider secrets to browser code or Git.

## Deploy

The project is deployed as a module Worker. Configure the Workers AI binding and the Workers.dev subdomain.

The Worker API routes are:

- `GET /api/health`
- `POST /api/chat` (requires a valid Supabase access token)
- `POST /api/video` (requires a valid Supabase access token)

## Database security

The Supabase migration `brain_x_ai_core` creates private user-owned tables with RLS policies. The public `anon` role has no table grants. The automatic-RLS helper's direct execute permissions are revoked; the database's event trigger can still invoke it as configured by Postgres.

## Video generation

The Video Studio currently requests a 5-second, 16:9 output from `runwayml/gen-4.5`. Cloudflare's published reference price is approximately **US$0.12 per second**, so the interface estimates **US$0.60** for a 5-second generation. Actual access, output format, and billed amount depend on Cloudflare account availability and pricing. The browser requires an explicit confirmation before each generation.

At this stage, generated video is returned to the browser for viewing/download; it is not yet stored in a durable video bucket. Cloudflare R2 and Stream were not enabled on the connected account when this MVP was created.

## Known limitations

- Live web search is not wired into the first release.
- Voice input and spoken AI replies depend on browser support and available speech voices.
- Video generation is wired to Runway Gen-4.5, but has not been run on this account yet; it requires account/model access and may fail if unavailable.
- Generated videos are currently downloaded by the browser rather than kept permanently in cloud storage.
