"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Node {
  constructor(tag) { this.tag = tag; this.children = []; this.dataset = {}; this.listeners = {}; this.classList = {toggle() {}}; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  addEventListener(name, callback) { this.listeners[name] = callback; }
  set innerHTML(_) { throw new Error("Render model text with textContent"); }
}

async function main() {
  const nodes = new Map();
  const html = fs.readFileSync("static/index.html", "utf8");
  const ids = new Set([...html.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]));
  assert.match(html.match(/<details id="trace-panel"[^>]*>([\s\S]*?)<\/details>/)?.[1] || "", /<section id="drafts"/,
    "Draft tool results must sit inside the folded Tool run");
  const get = id => { assert.ok(ids.has(id), `Missing DOM mount: ${id}`); if (!nodes.has(id)) nodes.set(id, new Node(id)); return nodes.get(id); };
  const timers = [];
  const draft = {draft_only: true, sent: false, recipient: "Sam", subject: "PTO request",
    body: '<img src=x onerror="unsafe()">', note: "Review this draft; it has not been sent."};
  let state = {employee_id: "E003", revision: 1, busy: false, result: {answer: "Draft prepared.", trace: [
    {name: "draft_hr_email", result: draft},
    {name: "draft_hr_email", result: {...draft, sent: true}},
    {name: "draft_hr_email", result: {...draft, draft_only: false}},
  ]}};
  const document = {getElementById: get, createElement: tag => new Node(tag),
    body: {append(script) { queueMicrotask(() => script.onload()); }}};
  const employeeCalls = [];
  const cases = JSON.parse(fs.readFileSync("evaluation/cases.json", "utf8")).map(({id, question, employee_id}) => ({id, question, employee_id}));
  const caseCalls = [], prompts = [];
  let bindingFails = false;
  const fetch = async (url, options) => {
    if (url.startsWith("/api/chat/session/")) {
      const body = JSON.parse(options.body); employeeCalls.push(body);
      assert.equal(options.method, "POST"); assert.equal(options.credentials, "same-origin");
      return {ok: true, json: async () => ({employee_id: body.employee_id, revision: 1})};
    }
    if (url === "/api/demo/evaluation-cases") return {ok: true, json: async () => ({cases})};
    if (url === "/api/demo/evaluation-case") {
      const body = JSON.parse(options.body); caseCalls.push(body);
      assert.equal(options.method, "POST"); assert.equal(options.credentials, "same-origin");
      if (bindingFails) return {ok: false, status: 409};
      const selected = cases.find(row => row.id === body.case_id);
      return {ok: true, json: async () => ({employee_id: selected.employee_id, revision: 10})};
    }
    return {ok: true, json: async () => url === "/api/me" ? {user: {email: "demo@example.test"}} :
      url === "/api/employees" ? {employees: [{employee_id: "E003", name: "Demo"}]} : state};
  };
  vm.runInNewContext(fs.readFileSync(process.argv[2] || "static/chat.js", "utf8"), {
    document, fetch, URL, localStorage: {getItem: () => "session"}, location: {origin: "https://example.test"},
    MutationObserver: class { observe() {} }, CustomEvent: class { constructor(type, detail) { this.type = type; Object.assign(this, detail); } },
    window: {dispatchEvent(event) { assert.equal(event.type, "anythingllm-embed-send-prompt"); prompts.push(event.detail.command); }}, setTimeout: callback => timers.push(callback),
  });
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(get("drafts").children.length, 1, "Only an unsent draft may be previewed");
  assert.equal(get("chat-results").hidden, false, "Answer details must show the draft and trace");
  assert.equal(get("trace-panel").hidden, false, "Tool-call trace must remain available");
  assert.equal(get("trace").children.filter(node => node.tag === "article").length, 3, "Keep all operational trace entries");
  assert.equal(get("trace-panel").open, false, "Every answer starts with its Tool run folded");
  const card = get("drafts").children[0];
  assert.equal(card.children[0].textContent, "Draft email · Not sent");
  assert.equal(card.children.find(child => child.tag === "pre").textContent, draft.body);
  assert.ok(card.children.some(child => child.textContent === "Subject: PTO request"));
  for (const [button, count] of [["pto-three", 3], ["pto-six", 6]]) {
    assert.equal(get(button).disabled, false);
    await get(button).listeners.click();
    assert.equal(get("employee").value, "E003");
    assert.deepEqual(employeeCalls.at(-1), {employee_id: "E003"});
    assert.equal(prompts.at(-1), `PTO comparison · ${count} passages\n\n${cases.find(row => row.id === "Q11").question}`);
    assert.match(get("comparison-status").textContent, /answer will appear in chat/);
  }
  assert.equal(prompts.length, 2);
  assert.ok(!ids.has("retrieval-three") && !ids.has("retrieval-six"), "Answers belong in existing chat, with no separate answer panels");
  for (const status of ["ok", "clarification", "limit", "unavailable", "timeout", "unsupported"]) {
    get("trace-panel").open = true;
    state = {employee_id: "E003", revision: state.revision + 1, busy: false,
      result: {status, answer: "A response without tool calls", trace: status === "limit" ? [{type: "quota", status: "exhausted"}] : []}};
    await timers.shift()();
    assert.equal(get("trace-panel").hidden, false, `${status} must retain a Tool run`);
    assert.equal(get("trace-panel").open, false, `${status} must fold a previously open Tool run`);
    assert.ok(get("trace").children.some(node => node.textContent === "No tools were run for this response."));
    get("trace-panel").open = true;
    await timers.shift()();
    assert.equal(get("trace-panel").open, true, "Polling the same response must allow inspection");
  }
  state = {employee_id: "E004", revision: 2, busy: false, result: {}};
  await timers.shift()();
  assert.equal(get("drafts").children.length, 0, "Reset/employee changes must clear the old draft");
  assert.equal(get("trace").children.length, 0, "Reset must clear old tool results");
  assert.equal(get("trace-panel").hidden, true);
  assert.equal(get("chat-results").hidden, true, "Hide empty answer details");
  assert.equal(get("evaluation-case").children.length, 25);
  assert.equal(get("evaluation-case").disabled, false);
  for (const row of cases) {
    get("evaluation-case").value = row.id;
    get("evaluation-case").listeners.change();
    assert.equal(get("evaluation-question").textContent, row.question);
    await get("run-case").listeners.click();
    assert.deepEqual(caseCalls.at(-1), {case_id: row.id, session_id: "session"});
    assert.equal(get("employee").value, row.employee_id || "");
    assert.equal(prompts.at(-1), row.question);
    assert.match(get("evaluation-status").textContent, /not automatically graded/);
  }
  assert.equal(prompts.length, 27);
  bindingFails = true;
  await get("run-case").listeners.click();
  assert.equal(prompts.length, 27, "A failed binding must not send the case question");
  assert.match(get("evaluation-status").textContent, /could not start/);
  checkWidgetHistory();
  console.log("Chat UI check passed: generated-answer controls, folded Tool runs, all25 cases and real widget event history.");
}
function checkWidgetHistory() {
  const bundle = fs.readFileSync(process.argv[3] || "static/widget/anythingllm-chat-widget.min.js", "utf8");
  const start = bundle.indexOf("function jS("), end = bundle.indexOf("function Ug(", start);
  assert.ok(start >= 0 && end > start, "Locate the actual vendored chat component");
  const hooks = [], listeners = new Map();
  let cursor = 0, effects = [];
  const U = {
    useState(initial) {
      const index = cursor++;
      if (!hooks[index]) hooks[index] = {value: initial};
      return [hooks[index].value, value => { hooks[index].value = typeof value === "function" ? value(hooks[index].value) : value; }];
    },
    useEffect(effect, dependencies) {
      const index = cursor++, previous = hooks[index];
      if (previous && dependencies.every((value, i) => Object.is(value, previous.dependencies[i]))) return;
      hooks[index] = {dependencies};
      effects.push(() => { previous?.cleanup?.(); hooks[index].cleanup = effect(); });
    },
  };
  const window = {addEventListener(name, callback) { listeners.set(name, callback); },
    removeEventListener(name, callback) { if (listeners.get(name) === callback) listeners.delete(name); }};
  const chat = vm.runInNewContext(`const yc="anythingllm-embed-send-prompt";${bundle.slice(start, end)};jS`, {
    U, window, w: {jsx() {}, jsxs() {}}, VS: {}, GS: {},
    Ss: {async streamChat(session, settings, message, receive) {
      receive({uuid: message, type: "textResponseChunk", textResponse: "**Draft · checking sources**\n\n", close: false});
      receive({uuid: message, type: "textResponseChunk", textResponse: "Live answer", close: false});
      assert.equal(hooks[2].value.at(-1).content, "**Draft · checking sources**\n\nLive answer",
        "Actual widget must append live chunks to the current draft bubble");
      assert.equal(hooks[1].value, true, "Keep input busy while the final answer is being checked");
      receive({uuid: message, type: "textResponse", textResponse: `Answer for ${message}`, close: true});
      assert.equal(hooks[2].value.at(-1).content, `Answer for ${message}`,
        "Final checked text must replace the live draft");
    }},
  });
  const props = {sessionId: "test", settings: {}, knownHistory: []};
  const render = () => { cursor = 0; effects = []; chat(props); effects.forEach(effect => effect()); };
  render();
  for (const command of ["PTO comparison 3", "PTO comparison 6"]) {
    listeners.get("anythingllm-embed-send-prompt")({detail: {command}});
    render(); render();
  }
  const history = hooks[2].value;
  assert.deepEqual(Array.from(history, row => row.content), ["PTO comparison 3", "Answer for PTO comparison 3",
    "PTO comparison 6", "Answer for PTO comparison 6"], "Repeated actual widget prompt events must preserve both answer bubbles");
  assert.equal(listeners.size, 1, "Effect cleanup must retain one current listener");
}
main().catch(error => { console.error(error); process.exitCode = 1; });
