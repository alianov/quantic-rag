# Quantic RAG prompt export

Markdown snapshots exported on 2026-11-13 from source revision [`a45a2d9`](https://github.com/alianov/quantic-rag/commit/a45a2d9bfce94c3c91d260ce8b48199bc7c09b5f). The application continues to read its prompts from Python; editing these files does not change runtime behavior. Refresh these snapshots when the source prompts change.

- [HR assistant system prompt](system.md) — generation rules (`SYSTEM`).
- [Answer evidence-check prompt and JSON schema](answer-check.md) — validation rules (`CHECK_SYSTEM`, `CHECK_SCHEMA`).
- [Runtime context and comparison prompts](runtime.md) — employee scope, message assembly, controlled PTO question, and checker evidence packet.
- [Tool descriptions](tools.md) — instructions advertised with the five MCP tools.
- [Evaluation user prompts](evaluation.md) — all 25 evaluation questions and employee selections.

User messages, retrieved policy text, employee tool results, and conversation history are populated at runtime. This export includes their structure, not live session data.
