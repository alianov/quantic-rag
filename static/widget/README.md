# AnythingLLM embedded widget

Vendored from the Tuttnauer RAG integration, preserving the MIT LICENSE.
The bundle retains its local completed-message identity fix: it does not create a
fresh inner React message key on every render. Quantic supplies its own backend
adapter and does not run AnythingLLM's vector store or server.
