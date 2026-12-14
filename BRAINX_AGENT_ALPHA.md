# Brain-X Agent Alpha

Brain-X Agent Alpha is the first working tool-runtime layer for the Brain-X project. It is intentionally separate from the self-trained language model: the tools can perform a small set of bounded tasks today, while open-ended language understanding remains unavailable until a Brain-X checkpoint is trained and installed.

## Current tools

- **Calculator** — arithmetic with parentheses, unary signs, and exponentiation. Expressions are parsed; JavaScript eval is not used.
- **Unit converter** — common length and mass units, plus Celsius/Fahrenheit/Kelvin.
- **Clock** — current date and time, with optional IANA timezone.
- **Wikipedia lookup** — retrieves a short English Wikipedia extract and includes the article URL. It is a source extract, not independent fact verification.
- **Text analyzer** — counts words, characters, sentences, and estimates reading time.
- **Private memory** — saves, lists, and deletes short memories only when the signed-in user explicitly asks. Passwords, API keys, access tokens, private keys, and financial secrets are rejected.
- **Multi-step plans** — executes 2–5 explicitly supplied read-only tool steps in sequence. It does not invent a plan using an LLM.
- **File analyzer** — inspects TXT, Markdown, CSV, JSON, Python, JavaScript, TypeScript, HTML, and CSS files up to 100 KB. It does not execute source code or persist uploaded contents.

## API

All authenticated endpoints require a valid Supabase access token:

`Authorization: Bearer <supabase-access-token>`

and the Supabase project API key:

`apikey: <supabase-publishable-or-anon-key>`

### Readiness

`GET /api/health`

Returns agent runtime readiness separately from the model checkpoints. A healthy Agent Alpha does **not** mean the language or video model is trained.

### Tool catalog

`GET /api/agent/tools`

Returns names and descriptions of the currently available tools.

### Run a task

`POST /api/agent/run`

Example request:

```json
{
  "task": "Calculate 24 * (6 + 3)"
}
```

Example response:

```json
{
  "ok": true,
  "reply": "24 * (6 + 3) = 216",
  "tool": "calculator",
  "modelReady": false
}
```

### File analyzer

`POST /api/agent/files/analyze`

Example request:

```json
{
  "filename": "sales.csv",
  "content": "month,revenue\nJan,100\nFeb,125"
}
```

The analyzer supports plain text/Markdown, CSV shape and row-width checks, JSON syntax/root inspection, and basic source-file statistics. Uploaded code is never executed. File contents are processed in memory for the request and are not written to chat history, the memory table, or object storage. The chat UI's attachment control has the same 100 KB limit.

### Private memories

Memories are opt-in. The agent does not silently save all chat messages.

- `GET /api/agent/memories` — list the signed-in user's own saved memories.
- `POST /api/agent/memories` — JSON body `{"label":"preferred format","content":"Use short explanations."}`
- `DELETE /api/agent/memories` — JSON body `{"label":"preferred format"}`

The database table has Row Level Security policies restricting SELECT, INSERT, UPDATE, and DELETE to rows whose `user_id` equals `auth.uid()`. Do not store passwords, credentials, financial secrets, or sensitive personal information.

In chat, the user can also write:
- `remember: label | information`
- `show my memories`
- `forget: label`

### Multi-step plan

`POST /api/agent/plan`

Example request:

```json
{
  "steps": [
    "Calculate 24 * (6 + 3)",
    "Convert 5 km to miles",
    "What is the current time in Asia/Karachi"
  ]
}
```

Plans accept 2–5 explicit tasks and execute them sequentially. Current plans are limited to the existing read-only tools; unsupported steps are identified rather than executed. This is deterministic orchestration, not autonomous LLM planning.

In chat, the same feature is available with a `plan:` heading followed by one task per line.

### Chat UI adapter

`POST /api/chat` accepts the message-array format used by the web interface. Supported requests are routed to the same tool runtime. Unsupported open-ended prompts receive an honest explanation that the base model is not trained yet.

## Security and limits

- Mutating tools (writing files, deleting resources, deploying code, spending money, or changing account settings) are not exposed.
- The agent verifies Supabase access tokens before running user tasks.
- Request text is limited to 4,000 characters.
- The runtime does not call a hosted LLM API or a third-party inference model.
- The Wikipedia tool makes a read-only request to the English Wikipedia API.
- This is an early tool-using runtime, not an autonomous general-purpose AI and not a substitute for a trained Brain-X model.

## Next stages

1. Add tests and telemetry for tool calls and input validation.
2. Add a secure, reviewable task planner once a Brain-X model can produce structured tool requests.
3. Connect the self-trained Brain-X inference service when a useful checkpoint exists.
4. Add memory and knowledge retrieval with explicit retention and deletion controls.
5. Add separate, independently trained speech, image, and video systems when suitable datasets and compute are available.
