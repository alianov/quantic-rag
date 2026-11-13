"""AnythingLLM widget adapter and authenticated HR chat API."""
import asyncio
from dataclasses import dataclass, field
import json
from pathlib import Path
from string import punctuation
import time
from urllib.parse import quote
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from quantic import agent
from quantic.auth import current_user, write_user

ROOT = Path(__file__).resolve().parents[1]
PTO_COMPARISON_QUERY = agent.PTO_COMPARISON_QUERY
app = FastAPI(title="Quantic HR assistant", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@dataclass
class Conversation:
    employee_id: str | None
    history: list = field(default_factory=list)
    result: dict = field(default_factory=dict)
    revision: int = 0
    touched: float = field(default_factory=time.monotonic)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


# ponytail: one worker, process-local demo history; add shared storage before scaling workers.
sessions: dict[tuple[str, str], Conversation] = {}


def employees():
    records = json.loads((ROOT / "mock_data/employees.json").read_text())
    return records if isinstance(records, list) else records["employees"]


def evaluation_cases():
    return [{key: row[key] for key in ("id", "question", "employee_id")}
            for row in json.loads((ROOT / "evaluation/cases.json").read_text())]


def conversation(user, session_id):
    try:
        if str(UUID(str(session_id))) != str(session_id):
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(400, "A canonical session UUID is required") from None
    now = time.monotonic()
    for key in list(sessions):
        if now - sessions[key].touched > 3600 and not sessions[key].lock.locked():
            del sessions[key]
    key = (user["sub"], str(session_id))
    if key not in sessions:
        if len(sessions) >= 256:
            raise HTTPException(503, "Chat capacity reached; retry later")
        sessions[key] = Conversation(employees()[0]["employee_id"])
    sessions[key].touched = now
    return sessions[key]


def set_employee(state, employee_id):
    if not isinstance(employee_id, str) or employee_id not in {row["employee_id"] for row in employees()}:
        raise HTTPException(400, "Choose a listed synthetic employee")
    if state.employee_id != employee_id:
        state.employee_id = employee_id
        state.history.clear()
        state.result.clear()
        state.revision += 1


async def payload(request):
    body = bytearray()
    async for part in request.stream():
        body.extend(part)
        if len(body) > 16384:
            raise HTTPException(413, "Request is too large")
    try:
        value = json.loads(body)
        if not isinstance(value, dict):
            raise ValueError()
        return value
    except (ValueError, TypeError):
        raise HTTPException(400, "A JSON object is required") from None


def widget_text(answer, citations=()):
    """Attach each reply's sources for display, without changing the model's history."""
    def plain(value):
        return str(value).translate(str.maketrans({mark: "\\" + mark for mark in punctuation}))

    sources = []
    for source in citations:
        if not isinstance(source, dict) or not isinstance(source.get("document_id"), str) or not source["document_id"]:
            continue
        document_id = source["document_id"]
        title = " ".join(str(source.get("title") or document_id).split())
        labels = [document_id, source.get("section")]
        url = "/api/policies/" + quote(document_id, safe="")
        page = source.get("page_start")
        if type(page) is int and page > 0:
            labels.append(f"page {page}")
            url += f"#page={page}"
        label = " · ".join(" ".join(str(value).split()) for value in labels if value)
        entry = f"**{plain(title)}**\n\n[{plain(label)}]({url})"
        snippet = str(source.get("snippet") or source.get("text") or "")[:500]
        if snippet:
            entry += "\n\n" + "\n".join("> " + plain(line) for line in snippet.splitlines())
        sources.append(entry)
    return answer + "\n\n### Sources\n\n" + "\n\n".join(sources) if sources else answer


async def run_chat(user, session_id, message, employee_id=None, *, started=None, on_draft=None):
    if not isinstance(message, str) or not 0 < len(message.strip()) <= 4000:
        raise HTTPException(400, "Message must contain 1–4000 characters")
    state = conversation(user, session_id)
    if state.lock.locked():
        raise HTTPException(409, "This conversation already has a request running")
    async with state.lock:
        if employee_id is not None:
            set_employee(state, employee_id)
        retrieval_k = next((k for k in (3, 6) if message == comparison_prompt(k)), None)
        if retrieval_k is not None and state.employee_id != "E003":
            raise HTTPException(400, "Select Maya Ellis for the fixed PTO comparison")
        revision = state.revision
        if started is not None:
            started.set_result((state, revision))
        failed = False
        options = {"on_draft": on_draft} if on_draft is not None else {}
        try:
            if retrieval_k is not None:
                result = await agent.answer(PTO_COMPARISON_QUERY, "E003", history=[], retrieval_k=retrieval_k, **options)
                result["comparison"] = {"retrieval_k": retrieval_k, "query": PTO_COMPARISON_QUERY}
            else:
                result = await agent.answer(message.strip(), state.employee_id, history=list(state.history), **options)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            failed = True
            result = {"answer": "The service is temporarily unavailable. Please try again.", "citations": [],
                      "snippets": [], "trace": [{"type": "error", "error": type(error).__name__}], "status": "unavailable"}
        if state.revision != revision:
            return {"answer": "The conversation changed while answering. Ask again for the selected employee.",
                    "citations": [], "snippets": [], "trace": [], "status": "clarification"}
        if not failed:
            state.history.extend([{"role": "user", "content": message.strip()},
                                  {"role": "assistant", "content": result["answer"],
                                   "citations": result.get("citations", [])}])
        state.history[:] = state.history[-12:]
        state.result = result
        state.revision += 1
        state.touched = time.monotonic()
        return result


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin"})
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = ("no-store, no-transform" if
            response.headers.get("content-type", "").startswith("text/event-stream") else "no-store")
    return response


@app.get("/health")
async def health():
    try:
        result = await agent.health()
        return JSONResponse(result, status_code=200 if result.get("status") == "ok" else 503)
    except (TimeoutError, RuntimeError, OSError):
        return JSONResponse({"status": "unavailable", "database": False, "mcp": False}, status_code=503)


@app.get("/")
@app.get("/chat")
def chat_page(user=Depends(current_user)):
    return FileResponse(ROOT / "static/index.html")


@app.get("/api/me")
def me(user=Depends(current_user)):
    return {"authenticated": True, "user": user}


@app.get("/api/employees")
def employee_list(user=Depends(current_user)):
    return {"employees": [{"employee_id": row["employee_id"], "name": row["name"],
                           "work_state": row.get("work_state")} for row in employees()]}


@app.post("/api/chat")
async def chat(request: Request, user=Depends(write_user)):
    body = await payload(request)
    return await run_chat(user, body.get("session_id"), body.get("message"), body.get("employee_id"))


def comparison_prompt(k):
    return f"PTO comparison · {k} passages\n\n{PTO_COMPARISON_QUERY}"


@app.get("/api/demo/evaluation-cases")
def evaluation_case_list(user=Depends(current_user)):
    return {"cases": evaluation_cases()}


@app.post("/api/demo/evaluation-case")
async def bind_evaluation_case(request: Request, user=Depends(write_user)):
    body = await payload(request)
    case = next((row for row in evaluation_cases() if row["id"] == body.get("case_id")), None)
    if set(body) != {"case_id", "session_id"} or case is None:
        raise HTTPException(400, "Choose a listed evaluation case")
    state = conversation(user, body.get("session_id"))
    if state.lock.locked():
        raise HTTPException(409, "Wait for the current answer before running a case")
    # The trusted case catalog includes intentional no-employee and unknown-ID tests.
    state.employee_id = case["employee_id"]
    state.history.clear()
    state.result.clear()
    state.revision += 1
    return {"employee_id": state.employee_id, "revision": state.revision}


@app.get("/api/chat/state/{session_id}")
async def state(session_id: str, user=Depends(current_user)):
    state = conversation(user, session_id)
    return {"employee_id": state.employee_id, "revision": state.revision, "busy": state.lock.locked(),
            "result": state.result}


@app.post("/api/chat/session/{session_id}")
async def select_employee(session_id: str, request: Request, user=Depends(write_user)):
    body = await payload(request)
    state = conversation(user, session_id)
    set_employee(state, body.get("employee_id"))
    return {"employee_id": state.employee_id, "revision": state.revision}


@app.get("/api/chat/embed/quantic-chat/{session_id}")
async def history(session_id: str, user=Depends(current_user)):
    return {"history": [
        {"role": item["role"], "content": widget_text(item["content"], item.get("citations", []))
         if item["role"] == "assistant" else item["content"]}
        for item in conversation(user, session_id).history
    ]}


async def cancel_answer(task):
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


class ChatStreamingResponse(StreamingResponse):
    def __init__(self, content, answer_task):
        self.answer_task = answer_task
        super().__init__(content, media_type="text/event-stream",
                         headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"})

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            await cancel_answer(self.answer_task)
            await self.body_iterator.aclose()


@app.post("/api/chat/embed/quantic-chat/stream-chat")
async def widget_chat(request: Request, user=Depends(write_user)):
    body = await payload(request)
    started = asyncio.get_running_loop().create_future()
    drafts = asyncio.Queue(maxsize=1)

    def on_draft(text):
        if drafts.full():
            drafts.get_nowait()
        drafts.put_nowait(text)

    task = asyncio.create_task(run_chat(user, body.get("sessionId"), body.get("message"),
                                      started=started, on_draft=on_draft))
    try:
        await asyncio.wait({task, started}, return_when=asyncio.FIRST_COMPLETED)
        if task.done():
            task.result()  # Keep validation failures as HTTP errors before stream headers.
        state, revision = started.result()
    except BaseException:
        await cancel_answer(task)
        raise
    finally:
        started.cancel()

    event = {"uuid": str(uuid4()), "type": "textResponseChunk", "textResponse": "**Draft · checking sources**\n\n",
             "sources": [], "close": False}

    async def stream():
        try:
            yield "data: " + json.dumps(event) + "\n\n"
            displayed = ""
            while not task.done():
                update = asyncio.create_task(drafts.get())
                try:
                    await asyncio.wait({task, update}, return_when=asyncio.FIRST_COMPLETED)
                    if (update.done() and state.revision == revision
                            and sessions.get((user["sub"], str(body["sessionId"]))) is state):
                        text = update.result()
                        if text.startswith(displayed) and len(text) > len(displayed):
                            delta, displayed = text[len(displayed):], text
                            yield "data: " + json.dumps({**event, "textResponse": delta}) + "\n\n"
                finally:
                    update.cancel()
                    await asyncio.gather(update, return_exceptions=True)
            try:
                result = await task
                if (sessions.get((user["sub"], str(body["sessionId"]))) is not state
                        or state.revision != revision + 1 or state.result is not result):
                    text = "The conversation changed while answering. Ask again for the selected employee."
                else:
                    text = widget_text(result["answer"], result.get("citations", []))
            except Exception:
                text = "The service is temporarily unavailable. Please try again."
            yield "data: " + json.dumps({**event, "type": "textResponse", "textResponse": text, "close": True}) + "\n\n"
        finally:
            await cancel_answer(task)

    return ChatStreamingResponse(stream(), task)


@app.delete("/api/chat/embed/quantic-chat/{session_id}")
async def reset(session_id: str, user=Depends(write_user)):
    state = conversation(user, session_id)
    state.history.clear()
    state.result.clear()
    state.revision += 1
    return {"success": True}


@app.get("/api/policies/{document_id}")
async def policy(document_id: str, user=Depends(current_user)):
    from quantic.retrieval import policy_path
    try:
        path = await policy_path(document_id)
    except (ValueError, KeyError, FileNotFoundError):
        raise HTTPException(404, "Policy not found") from None
    content_type = "application/pdf" if path.suffix.lower() == ".pdf" else "text/plain; charset=utf-8"
    return FileResponse(path, media_type=content_type,
                        headers={"Content-Security-Policy": "sandbox; default-src 'none'"})
