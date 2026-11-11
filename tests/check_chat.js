"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Node {
  constructor(tag) { this.tag = tag; this.children = []; this.dataset = {}; this.classList = {toggle() {}}; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  addEventListener() {}
  set innerHTML(_) { throw new Error("Render model text with textContent"); }
}

async function main() {
  const nodes = new Map();
  const ids = new Set([...fs.readFileSync("static/index.html", "utf8").matchAll(/\bid="([^"]+)"/g)].map(match => match[1]));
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
  const fetch = async url => ({ok: true, json: async () => url === "/api/me" ? {user: {email: "demo@example.test"}} :
    url === "/api/employees" ? {employees: [{employee_id: "E003", name: "Demo"}]} : state});
  vm.runInNewContext(fs.readFileSync(process.argv[2] || "static/chat.js", "utf8"), {
    document, fetch, URL, localStorage: {getItem: () => "session"}, location: {origin: "https://example.test"},
    MutationObserver: class { observe() {} }, window: {}, setTimeout: callback => timers.push(callback),
  });
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(get("drafts").children.length, 1, "Only an unsent draft may be previewed");
  assert.equal(get("chat-results").hidden, false, "Answer details must show the draft and trace");
  assert.equal(get("trace-panel").hidden, false, "Tool-call trace must remain available");
  assert.equal(get("trace").children.length, 3, "Keep all operational trace entries");
  const card = get("drafts").children[0];
  assert.equal(card.children[0].textContent, "Draft email · Not sent");
  assert.equal(card.children.find(child => child.tag === "pre").textContent, draft.body);
  assert.ok(card.children.some(child => child.textContent === "Subject: PTO request"));
  state = {employee_id: "E004", revision: 2, busy: false, result: {}};
  await timers.shift()();
  assert.equal(get("drafts").children.length, 0, "Reset/employee changes must clear the old draft");
  assert.equal(get("trace").children.length, 0, "Reset must clear old tool results");
  assert.equal(get("trace-panel").hidden, true);
  assert.equal(get("chat-results").hidden, true, "Hide empty answer details");
  console.log("Draft and trace check passed: plain text, unsent only, trace retained, reset clears both.");
}
main().catch(error => { console.error(error); process.exitCode = 1; });
