# Brain-X Agent Alpha

Brain-X Agent Alpha is the first working tool-runtime layer for the Brain-X project. It is intentionally separate from the self-trained language model: the tools can perform a small set of bounded tasks today, while open-ended language understanding remains unavailable until a Brain-X checkpoint is trained and installed.

## Current tools

- **Calculator** — arithmetic with parentheses, unary signs, and exponentiation. Expressions are parsed; JavaScript eval is not used.
- **Unit converter** — common length and mass units, plus Celsius/Fahrenheit/Kelvin.
- **Clock** — current date and time, with optional IANA timezone.
- **Wikipedia lookup** — retrieves a short English Wikipedia extract and includes the article URL. It is a source extract, not independent fact verification.
- **Text analyzer** — counts words, characters, sentences, and estimates reading time.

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
