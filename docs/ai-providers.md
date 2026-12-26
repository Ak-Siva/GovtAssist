# AI provider architecture

## Public deployment

The public application defaults to `LLM_PROVIDER=none`. LangGraph still orchestrates language detection, intent classification, source retrieval, clarification and safety checks. When no model is enabled, the response composer uses deterministic templates and only approved service knowledge.

This is intentional: an unavailable model must not make the citizen workflow fail, and the assistant must never invent eligibility rules, document requirements, fees or deadlines.

## Local development

The optional `ollama` provider is available only when all of these conditions hold:

- `APP_ENV` is not `production`.
- `LLM_PROVIDER=ollama`.
- Ollama is running on a loopback address such as `http://127.0.0.1:11434`.

The default model is `qwen3:4b`. If Ollama is not installed, is unavailable, or returns an error, the application falls back to the deterministic response. Ollama must not be exposed through a public IP, reverse proxy or tunnel.

## Future providers

A remote provider may be added only after its current terms, age requirements, data handling, retention, regional availability and free-tier limits have been reviewed for the application's intended audience. Provider adapters must be replaceable, server-side, and disabled by default. No adapter may silently fall back to a paid model.

Government requirements must continue to come from the verified knowledge catalogue, not model memory. Model output is for phrasing only; the public application must retain source links and safety boundaries.
