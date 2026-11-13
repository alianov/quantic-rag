# AnythingLLM embedded widget

Vendored from the Tuttnauer RAG integration, preserving the MIT LICENSE.
The bundle retains its local completed-message identity fix: it does not create a
fresh inner React message key on every render. Quantic supplies its own backend
adapter and does not run AnythingLLM's vector store or server.

Local patch (2026-11-12): the prompt-event effect now depends on current chat
history (`[i]`), so repeated demo-button events keep earlier questions and answers.
The cleanup still removes the previous listener. No other bundle code changed.
The regression check runs the actual vendored chat function with a small hook
harness in `node tests/check_chat.js`. The MIT LICENSE is unchanged.

Bundle SHA-256 before: `de7a20594df81ff1e5c6719aa2fac31d9f7201636a636e179b7142a427ba3376`.
Bundle SHA-256 after: `f396c2b73beed14fda1c7585f716df8146d12c616c8cae173382fee9b4a4bc62`.
