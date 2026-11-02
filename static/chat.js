"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const sessionKey = "allm_quantic-chat_session_id";
  const allowance = "50 AI messages/day shared · Eight tool calls maximum · 60-second overall limit";
  let revision = -1;
  let stopped = false;
  let syncing = false;
  let syncPromise = Promise.resolve();
  const notice = (message, error = false) => { $("notice").textContent = message; $("notice").classList.toggle("error", error); };
  const element = (tag, text) => { const node = document.createElement(tag); node.textContent = text; return node; };
  function sessionId() { try { return localStorage.getItem(sessionKey); } catch { return null; } }
  async function checked(response) {
    if (!response.ok) {
      if ([401, 403].includes(response.status)) { stopped = true; throw new Error("Your access session ended. Refresh this page to sign in again."); }
      throw new Error(response.status === 503 ? "The service is temporarily unavailable. Please retry shortly." : "The request could not be completed.");
    }
    return response.json();
  }
  function render(state) {
    notice(state.busy ? "Preparing a grounded answer…" : allowance);
    if (state.revision === revision) return;
    revision = state.revision;
    const result = state.result || {};
    $("drafts").replaceChildren(); $("citations").replaceChildren(); $("trace").replaceChildren();
    const citations = Array.isArray(result.citations) ? result.citations : [];
    $("evidence-empty").hidden = Boolean(result.answer);
    citations.forEach(source => {
      const card = document.createElement("article");
      card.append(element("h3", source.title || source.document_id || "Policy"));
      const link = element("a", [source.document_id, source.section, source.page_start ? `page ${source.page_start}` : ""].filter(Boolean).join(" · "));
      link.href = `/api/policies/${encodeURIComponent(source.document_id)}` + (source.page_start ? `#page=${Number(source.page_start)}` : "");
      link.target = "_blank"; link.rel = "noopener noreferrer";
      card.append(link, element("p", source.snippet || source.text || ""));
      $("citations").append(card);
    });
    (Array.isArray(result.trace) ? result.trace : []).forEach((step, index) => {
      if (step.name === "draft_hr_email" && step.result?.draft_only === true && step.result.sent === false) {
        const draft = step.result;
        const card = document.createElement("article");
        card.append(element("h3", "Draft email · Not sent"), element("p", `To: ${draft.recipient}`),
          element("p", `Subject: ${draft.subject}`), element("pre", draft.body), element("p", draft.note));
        $("drafts").append(card);
      }
      const item = document.createElement("article");
      item.append(element("h3", `${index + 1}. ${step.tool || step.name || step.type || "Result"}`));
      item.append(element("pre", JSON.stringify(step, null, 2))); $("trace").append(item);
    });
    $("trace-panel").hidden = !Array.isArray(result.trace) || !result.trace.length;
    notice(state.busy ? "Preparing a grounded answer…" : allowance);
  }
  async function syncEmployee() {
    const id = sessionId(); if (!id) return;
    syncing = true; $("chat-stage").inert = true;
    try {
      await checked(await fetch(`/api/chat/session/${encodeURIComponent(id)}`, {method: "POST", credentials: "same-origin", headers: {"Content-Type": "application/json"}, body: JSON.stringify({employee_id: $("employee").value})}));
      revision = -1;
    } finally { syncing = false; $("chat-stage").inert = false; }
  }
  $("employee").addEventListener("change", () => {
    syncPromise = syncPromise.then(syncEmployee).catch(error => notice(error.message, true));
    syncPromise.then(() => { if (!stopped) location.reload(); });
  });
  async function demo(message) {
    try {
      await syncPromise; await syncEmployee();
      window.dispatchEvent(new CustomEvent("anythingllm-embed-send-prompt", {detail: {command: message}}));
    } catch (error) { notice(error.message, true); }
  }
  $("pto").addEventListener("click", () => demo("Can I take PTO from 2026-11-09 through 2026-11-11? Check my balance and explain the approval requirements. Draft a request to my manager if appropriate."));
  $("remote").addEventListener("click", () => demo("Can I work from Canada from 2026-11-09 through 2026-12-18? Check my profile, remote-work and security policies, and explain the required approvals. Draft a manager request if appropriate."));
  async function poll() {
    if (stopped) return;
    const id = sessionId();
    if (id && !syncing) {
      try { render(await checked(await fetch(`/api/chat/state/${encodeURIComponent(id)}`, {credentials: "same-origin", cache: "no-store"}))); }
      catch (error) { notice(error.message, true); }
    }
    setTimeout(poll, 1500);
  }
  async function init() {
    try {
      const me = await checked(await fetch("/api/me", {credentials: "same-origin"}));
      $("identity").textContent = me.user.email;
      const data = await checked(await fetch("/api/employees", {credentials: "same-origin"}));
      data.employees.forEach(employee => { const option = element("option", `${employee.employee_id} · ${employee.name}`); option.value = employee.employee_id; $("employee").append(option); });
      const existing = sessionId();
      if (existing) {
        const state = await checked(await fetch(`/api/chat/state/${encodeURIComponent(existing)}`, {credentials: "same-origin", cache: "no-store"}));
        $("employee").value = state.employee_id;
      }
      const observer = new MutationObserver(() => {
        const widget = document.getElementById("anything-llm-embed-chat-container");
        if (!widget) return;
        $("chat-stage").append(widget.parentElement); observer.disconnect();
      });
      observer.observe(document.body, {childList: true, subtree: true});
      const script = document.createElement("script"); script.src = "/static/widget/anythingllm-chat-widget.min.js";
      Object.assign(script.dataset, {embedId: "quantic-chat", baseApiUrl: new URL("/api/chat/embed", location.origin).href,
        assistantName: "Northwind HR assistant", greeting: "Choose a synthetic employee, then ask about company policies, PTO or remote work.",
        defaultMessages: "What is our PTO policy?", openOnLoad: "on", windowHeight: "100%", windowWidth: "100%",
        buttonColor: "#006c68", userBgColor: "#006c68", assistantBgColor: "#ffffff", sendMessageText: "Ask about HR policies…", resetChatText: "Reset conversation", noSponsor: "true"});
      script.onerror = () => notice("Chat could not load. Refresh to try again.", true);
      script.onload = () => { $("employee").disabled = false; $("pto").disabled = false; $("remote").disabled = false; poll(); };
      document.body.append(script);
    } catch (error) { notice(error.message, true); }
  }
  init();
})();
