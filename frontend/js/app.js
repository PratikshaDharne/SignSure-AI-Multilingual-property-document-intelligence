(() => {
"use strict";
const $ = (s, r = document) => r.querySelector(s);
const app = $("#app");
const S = { token: localStorage.getItem("ss_token"), user: null, ui: localStorage.getItem("ss_ui") || "en", meta: null, files: [], cur: null, tab: "overview", sev: "all", chat: [] };
const t = (k) => (I18N[S.ui] && I18N[S.ui][k]) || I18N.en[k] || k;

// Escape every dynamic value: document text is user-controlled.
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const toast = (m) => { const el = $("#toast"); el.textContent = m; el.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove("show"), 3500); };

async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (S.token) headers.Authorization = "Bearer " + S.token;
  if (opts.json) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
  const r = await fetch("/api" + path, { ...opts, headers });
  if (r.status === 401 && S.token) { logout(true); throw new Error("Session expired. Please log in again."); }
  if (!r.ok) {
    let msg = r.statusText;
    try { const j = await r.json(); msg = typeof j.detail === "string" ? j.detail : Array.isArray(j.detail) ? j.detail.map((d) => d.msg).join("; ") : msg; } catch (e) {}
    throw new Error(msg);
  }
  return opts.raw ? r : r.json();
}

function setSession(res) {
  S.token = res.token; S.user = res.user;
  localStorage.setItem("ss_token", res.token);
  S.ui = res.user.preferred_language || S.ui; localStorage.setItem("ss_ui", S.ui);
}
function logout(silent) {
  S.token = null; S.user = null; localStorage.removeItem("ss_token");
  if (!silent) toast("Logged out");
  location.hash = "#/login";
}

// ---------- layout ----------
function renderTop() {
  const r = route().name;
  const links = S.user
    ? [["dashboard", "nav_dashboard"], ["upload", "nav_upload"], ["assistant", "nav_assistant"], ["profile", "nav_profile"]]
    : [["", "nav_home"]];
  $("#topbar").innerHTML = `<div class="wrap">
    <a class="brand" href="#/"><img src="/favicon.svg" alt="" width="30" height="30"><span>${esc(t("brand"))}</span></a>
    <nav class="nav" aria-label="Main">${links.map(([h, k]) => `<a href="#/${h}" class="${r === (h || "home") ? "active" : ""}">${esc(t(k))}</a>`).join("")}</nav>
    <select class="sm" id="ui-lang" aria-label="${esc(t("language"))}">${Object.entries({ en: "English", hi: "हिन्दी", mr: "मराठी" }).map(([k, v]) => `<option value="${k}" ${S.ui === k ? "selected" : ""}>${v}</option>`).join("")}</select>
    ${S.user ? `<button class="btn ghost sm" id="logout">${esc(t("logout"))}</button>` : `<a class="btn ghost sm" href="#/login">${esc(t("login"))}</a>`}
  </div>`;
  $("#ui-lang").onchange = (e) => { S.ui = e.target.value; localStorage.setItem("ss_ui", S.ui); document.documentElement.lang = S.ui; render(); };
  const lo = $("#logout"); if (lo) lo.onclick = () => logout();
}

function route() {
  const h = location.hash.replace(/^#\/?/, "");
  const [name, id] = h.split("/");
  return { name: name || "home", id };
}

async function render() {
  const r = route();
  renderTop();
  const protectedRoutes = ["dashboard", "upload", "analysis", "assistant", "profile"];
  if (protectedRoutes.includes(r.name) && !S.token) { location.hash = "#/login"; return; }
  if (S.token && !S.user) { try { S.user = await api("/auth/me"); } catch (e) { return; } renderTop(); }
  if (!S.meta) { try { S.meta = await api("/meta"); } catch (e) { S.meta = { states: [], languages: { en: "English", hi: "हिन्दी", mr: "मराठी" } }; } }
  if (route().name !== r.name) return; // superseded by a newer navigation
  const fn = { home, login: () => auth("login"), register: () => auth("register"), dashboard, upload, analysis, assistant, profile }[r.name] || home;
  app.innerHTML = `<div class="wrap section"><span class="spinner"></span> ${esc(t("loading"))}</div>`;
  try { await fn(r); } catch (e) { app.innerHTML = `<div class="wrap section"><div class="card"><h3>${esc(t("error"))}</h3><p class="err">${esc(e.message)}</p></div></div>`; }
  app.focus({ preventScroll: true });
}

// ---------- pages ----------
function home() {
  const f = [["f1t", "f1d", "📄"], ["f2t", "f2d", "🗣️"], ["f3t", "f3d", "⚠️"], ["f4t", "f4d", "🔎"], ["f5t", "f5d", "⚖️"], ["f6t", "f6d", "📑"]];
  app.innerHTML = `<div class="wrap">
    <section class="hero"><h1>${esc(t("hero_title"))}</h1><p>${esc(t("hero_sub"))}</p>
      <div class="actions"><a class="btn" href="#/${S.user ? "upload" : "register"}">${esc(t("cta_start"))}</a>${S.user ? "" : `<a class="btn ghost" href="#/login">${esc(t("cta_login"))}</a>`}</div></section>
    <section class="section"><h2>${esc(t("feat_title"))}</h2><div class="grid g3">${f.map(([a, b, i]) => `<div class="card"><div style="font-size:1.6rem" aria-hidden="true">${i}</div><h3>${esc(t(a))}</h3><p class="muted">${esc(t(b))}</p></div>`).join("")}</div></section>
    <section class="section"><h2>${esc(t("how_title"))}</h2><div class="steps">${["s1", "s2", "s3", "s4"].map((s, i) => `<div class="card flat step"><b>${i + 1}</b><div>${esc(t(s))}</div></div>`).join("")}</div></section>
    <section class="section"><div class="notice">${esc(t("honest"))}</div></section></div>`;
}

function auth(mode) {
  const reg = mode === "register";
  app.innerHTML = `<div class="wrap"><form class="card auth" id="f" novalidate>
    <h2>${esc(t(reg ? "register" : "login"))}</h2>
    ${reg ? `<div class="field"><label for="n">${esc(t("name"))}</label><input id="n" type="text" autocomplete="name" required></div>
    <div class="field"><label for="rl">${esc(t("pref_lang"))}</label><select id="rl">${Object.entries({ en: "English", hi: "हिन्दी", mr: "मराठी" }).map(([k, v]) => `<option value="${k}" ${S.ui === k ? "selected" : ""}>${v}</option>`).join("")}</select></div>` : ""}
    <div class="field"><label for="e">${esc(t("email"))}</label><input id="e" type="email" autocomplete="email" required></div>
    <div class="field"><label for="p">${esc(t("password"))}</label><input id="p" type="password" autocomplete="${reg ? "new-password" : "current-password"}" minlength="8" required></div>
    <div class="err" id="err" role="alert"></div>
    <button class="btn" style="width:100%" id="go">${esc(t(reg ? "register" : "login"))}</button>
    <p class="small muted" style="text-align:center">${reg ? `<a href="#/login">${esc(t("login"))}</a>` : `<a href="#/register">${esc(t("register"))}</a>`}</p></form></div>`;
  $("#f").onsubmit = async (ev) => {
    ev.preventDefault(); $("#err").textContent = ""; const b = $("#go"); b.disabled = true;
    try {
      const body = { email: $("#e").value, password: $("#p").value };
      if (reg) { body.name = $("#n").value; body.preferred_language = $("#rl").value; }
      setSession(await api("/auth/" + mode, { method: "POST", json: body }));
      location.hash = "#/dashboard";
    } catch (e) { $("#err").textContent = e.message; b.disabled = false; }
  };
}

const riskPill = (r, label) => `<span class="pill ${esc(r)}">${esc(label || t(r))}</span>`;

async function dashboard() {
  const list = await api("/analyses");
  if (route().name !== "dashboard") return; // user navigated away while loading
  app.innerHTML = `<div class="wrap section"><div class="row spread"><h2 style="margin:0">${esc(t("dash_title"))}</h2><a class="btn" href="#/upload">${esc(t("nav_upload"))}</a></div>
   <div class="grid g3" style="margin-top:16px">${list.length ? list.map((a) => `<article class="card"><div class="row spread"><b>${esc(a.title)}</b>${riskPill(a.overall_risk)}</div>
     <p class="small muted">${esc(new Date(a.created_at + "Z").toLocaleString())} · ${a.documents.length} ${esc(t("docs").toLowerCase())}</p>
     <p class="small">${esc(a.summary)}</p>
     <div class="row"><a class="btn sm" href="#/analysis/${a.id}">${esc(t("open"))}</a><button class="btn danger sm" data-del="${a.id}">${esc(t("delete"))}</button></div></article>`).join("") : `<div class="card"><p>${esc(t("dash_empty"))}</p></div>`}</div></div>`;
  app.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => {
    if (!confirm(t("confirm_delete"))) return;
    await api("/analyses/" + b.dataset.del, { method: "DELETE" }); toast("✓"); dashboard();
  });
}

function upload() {
  S.files = [];
  const langs = Object.entries(S.meta.languages);
  app.innerHTML = `<div class="wrap section" style="max-width:760px"><h2>${esc(t("up_title"))}</h2><p class="muted">${esc(t("up_sub"))}</p>
   <form id="uf" class="card">
    <div class="drop" id="drop" tabindex="0" role="button" aria-label="${esc(t("drop"))}"><div style="font-size:2rem" aria-hidden="true">⬆️</div>${esc(t("drop"))}
      <div class="small muted">${esc((S.meta.allowed_extensions || []).join("  "))} · max ${S.meta.max_upload_mb || 15} MB</div></div>
    <input type="file" id="fi" multiple hidden accept="${esc((S.meta.allowed_extensions || []).join(","))}">
    <ul class="files" id="fl"></ul>
    <div class="grid g3">
      <div class="field"><label for="ti">${esc(t("analysis_title"))}</label><input id="ti" type="text" maxlength="150"></div>
      <div class="field"><label for="lg">${esc(t("output_lang"))}</label><select id="lg">${langs.map(([k, v]) => `<option value="${k}" ${S.ui === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></div>
      <div class="field"><label for="st">${esc(t("state"))}</label><select id="st"><option value=""></option>${S.meta.states.map((s) => `<option>${esc(s)}</option>`).join("")}</select></div>
    </div>
    <div class="err" id="err" role="alert"></div>
    <button class="btn" id="go" disabled>${esc(t("analyse"))}</button> <span id="busy" class="muted small"></span>
   </form></div>`;
  const drop = $("#drop"), fi = $("#fi");
  const draw = () => {
    $("#fl").innerHTML = S.files.map((f, i) => `<li><span>${esc(f.name)} <span class="muted small">(${(f.size / 1024).toFixed(0)} KB)</span></span><button type="button" data-rm="${i}" aria-label="Remove">✕</button></li>`).join("");
    $("#fl").querySelectorAll("[data-rm]").forEach((b) => b.onclick = () => { S.files.splice(+b.dataset.rm, 1); draw(); });
    $("#go").disabled = !S.files.length;
  };
  const add = (list) => { S.files.push(...Array.from(list)); S.files = S.files.slice(0, 10); draw(); };
  drop.onclick = () => fi.click();
  drop.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fi.click(); } };
  fi.onchange = () => { add(fi.files); fi.value = ""; };
  ["dragover", "dragenter"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => add(e.dataTransfer.files));
  $("#uf").onsubmit = async (e) => {
    e.preventDefault(); $("#err").textContent = "";
    const fd = new FormData();
    S.files.forEach((f) => fd.append("files", f));
    fd.append("language", $("#lg").value); fd.append("state", $("#st").value); fd.append("title", $("#ti").value);
    $("#go").disabled = true; $("#busy").innerHTML = `<span class="spinner"></span> ${esc(t("analysing"))}`;
    try { const res = await api("/analyses", { method: "POST", body: fd }); location.hash = "#/analysis/" + res.id; }
    catch (er) { $("#err").textContent = er.message; $("#go").disabled = false; $("#busy").textContent = ""; }
  };
}

async function analysis(r) {
  if (!S.cur || S.cur.id != r.id) { const cur = await api("/analyses/" + r.id); if (route().name !== "analysis") return; S.cur = cur; S.tab = "overview"; S.sev = "all"; }
  if (route().name !== "analysis") return;
  drawAnalysis();
}

function drawAnalysis() {
  const a = S.cur, rep = a.report;
  const tabs = [["overview", "tab_overview"], ["understand", "tab_understand"], ["risk", "tab_risk"], ["charges", "tab_charges"], ["verify", "tab_verify"], ["compare", "tab_compare"], ["report", "tab_report"]];
  app.innerHTML = `<div class="wrap section">
   <div class="row spread"><div><a href="#/dashboard" class="small">← ${esc(t("nav_dashboard"))}</a><h2 style="margin:.2rem 0">${esc(a.title)}</h2></div>
     <div class="row"><label class="small muted" for="al">${esc(t("language"))}</label><select class="sm" id="al">${Object.entries(S.meta.languages).map(([k, v]) => `<option value="${k}" ${rep.language === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></div></div>
   <div class="tabs" role="tablist">${tabs.map(([k, l]) => `<button role="tab" class="${S.tab === k ? "active" : ""}" data-tab="${k}" aria-selected="${S.tab === k}">${esc(t(l))}</button>`).join("")}</div>
   <div id="pane"></div></div>`;
  app.querySelectorAll("[data-tab]").forEach((b) => b.onclick = () => { S.tab = b.dataset.tab; drawAnalysis(); });
  $("#al").onchange = async (e) => {
    $("#pane").innerHTML = `<span class="spinner"></span> ${esc(t("loading"))}`;
    try { S.cur = await api(`/analyses/${a.id}/language`, { method: "POST", json: { language: e.target.value } }); drawAnalysis(); }
    catch (er) { toast(er.message); drawAnalysis(); }
  };
  ({ overview: paneOverview, understand: paneUnderstand, risk: paneRisk, charges: paneCharges, verify: paneVerify, compare: paneCompare, report: paneReport })[S.tab]($("#pane"), rep);
}

const stepsList = (rep) => `<ol>${rep.next_steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>`;

function paneOverview(el, rep) {
  const flags = rep.documents.reduce((n, d) => n + d.risk.flagged_clauses.length, 0);
  el.innerHTML = `<div class="grid g4">
    <div class="card"><div class="muted small">${esc(t("overall_risk"))}</div><div class="score">${riskPill(rep.overall_risk, rep.overall_risk_label)}</div></div>
    <div class="card"><div class="muted small">${esc(t("docs"))}</div><div class="score">${rep.documents.length}</div></div>
    <div class="card"><div class="muted small">${esc(t("flagged"))}</div><div class="score">${flags}</div></div>
    <div class="card"><div class="muted small">${esc(t("verify_status"))}</div><div style="margin-top:8px"><span class="pill ${rep.verification.overall === "verified" ? "verified" : rep.verification.overall === "discrepancies_found" ? "mismatch" : "review"}">${esc(t("vo_" + rep.verification.overall))}</span></div></div></div>
   <div class="card" style="margin-top:16px"><p>${esc(rep.summary)}</p><h3>${esc(t("next_steps"))}</h3>${stepsList(rep)}</div>
   <div class="card" style="margin-top:16px"><h3>${esc(t("docs"))}</h3><table><tbody>${rep.documents.map((d) => `<tr><td>${esc(d.filename)}</td><td>${esc(d.label)} <span class="muted small">(${Math.round(d.confidence * 100)}% ${esc(t("confidence"))}${d.ocr_used ? ", " + esc(t("ocr")) : ""})</span></td><td>${riskPill(d.risk.overall)}</td></tr>`).join("")}</tbody></table></div>
   <div class="notice" style="margin-top:16px">${esc(rep.disclaimer)}</div>`;
}

function paneUnderstand(el, rep) {
  el.innerHTML = rep.documents.map((d, i) => `<details ${i === 0 ? "open" : ""} class="card" style="margin-bottom:12px"><summary>${esc(d.filename)} — ${esc(d.label)}</summary>
    ${d.explanations.map((x) => `<div class="clause"><div class="orig"><b>${esc(t("original"))}:</b> ${esc(x.original.length > 420 ? x.original.slice(0, 420) + "…" : x.original)}</div>
      <div><b>${esc(t("simple"))}:</b> ${esc(x.simple)}</div>
      ${x.key_figures.length ? `<div class="small muted">${esc(x.figures_label || t("key_figures"))}: ${x.key_figures.map(esc).join(" · ")}</div>` : ""}
      ${x.watch_out ? `<div class="watch">⚠ ${esc(x.watch_out)}</div>` : ""}</div>`).join("")}</details>`).join("");
}

function paneRisk(el, rep) {
  const all = rep.documents.flatMap((d) => d.risk.flagged_clauses.map((f) => ({ ...f, doc: d.filename })));
  const shown = all.filter((f) => S.sev === "all" || f.severity === S.sev);
  const cats = {}; all.forEach((f) => (cats[f.label] = (cats[f.label] || 0) + 1));
  const max = Math.max(1, ...Object.values(cats));
  el.innerHTML = `<div class="notice">${esc(rep.risk_disclaimer)}</div>
   <div class="grid g3" style="margin-top:16px"><div class="card"><h3>${esc(t("overall_risk"))}</h3><div class="score">${riskPill(rep.overall_risk, rep.overall_risk_label)}</div></div>
    <div class="card" style="grid-column:span 2"><h3>${esc(t("tab_risk"))}</h3>${Object.entries(cats).map(([k, v]) => `<div class="small">${esc(k)} (${v})</div><div class="bar"><i style="width:${(v / max) * 100}%"></i></div>`).join("") || "—"}</div></div>
   <div class="row" style="margin:16px 0">${["all", "high", "medium", "low"].map((s) => `<button class="btn sm ${S.sev === s ? "" : "ghost"}" data-sev="${s}">${esc(t(s))}</button>`).join("")}</div>
   ${shown.map((f) => `<div class="clause flag ${esc(f.severity)}"><div class="row spread"><b>${esc(f.title)}</b>${riskPill(f.severity)}</div>
      <div class="small muted">${esc(f.doc)} · ${esc(f.label)}</div>
      <div class="orig" style="margin-top:6px"><mark>${esc(f.clause_text.length > 360 ? f.clause_text.slice(0, 360) + "…" : f.clause_text)}</mark></div>
      <div>${esc(f.why)}</div><div class="small muted"><i>${esc(f.suggestion)}</i></div></div>`).join("") || `<p class="muted">—</p>`}
   ${rep.documents.map((d) => { const m = [...d.risk.missing_obligations, ...d.risk.contradictions]; return m.length ? `<div class="card" style="margin-top:14px"><h3>${esc(d.filename)}: ${esc(t("missing_oblig"))} / ${esc(t("contradictions"))}</h3><ul>${m.map((x) => `<li><b>${esc(x.title)}</b> — ${esc(x.why)}</li>`).join("")}</ul></div>` : ""; }).join("")}`;
  el.querySelectorAll("[data-sev]").forEach((b) => b.onclick = () => { S.sev = b.dataset.sev; drawAnalysis(); });
}

function paneVerify(el, rep) {
  const v = rep.verification;
  el.innerHTML = `<div class="card"><div class="row spread"><h3 style="margin:0">${esc(t("verify_status"))}</h3><span class="pill ${v.overall === "verified" ? "verified" : v.overall === "discrepancies_found" ? "mismatch" : "review"}">${esc(t("vo_" + v.overall))}</span></div><p class="small muted">${esc(v.note)}</p></div>
   <div style="margin-top:14px">${v.checks.length ? v.checks.map((c) => `<div class="card" style="margin-bottom:10px"><div class="row spread"><b>${esc(c.title)}</b><span class="pill ${esc(c.status)}">${esc(t("st_" + c.status))}</span></div><p style="margin:.4rem 0 0">${esc(c.detail)}</p></div>`).join("") : `<p>${esc(t("no_checks"))}</p>`}</div>`;
}

function paneCharges(el, rep) {
  const rows = rep.charges || [];
  el.innerHTML = `<div class="card" style="overflow:auto"><h3>${esc(t("charges_title"))}</h3><p class="small muted">${esc(t("charges_sub"))}</p>${rows.length ? `<table><thead><tr><th>${esc(t("th_doc"))}</th><th>${esc(t("th_charge"))}</th><th>${esc(t("th_amount"))}</th><th>${esc(t("th_freq"))}</th><th>${esc(t("th_when"))}</th><th>${esc(t("th_clause"))}</th></tr></thead><tbody>${rows.map((r) => `<tr><td class="small">${esc(r.doc)}</td><td><b>${esc(r.type_label)}</b></td><td><b>${esc(r.amount)}</b></td><td>${esc(r.frequency)}</td><td>${esc(r.condition)}</td><td class="small muted">${esc(r.clause)}${r.page ? ` (${esc(t("page"))} ${r.page})` : ""}</td></tr>`).join("")}</tbody></table>` : `<p>${esc(t("no_charges"))}</p>`}</div>`;
}

function paneCompare(el, rep) {
  const c = rep.consistency;
  const rows = rep.documents.map((d) => { const e = d.entities; return `<tr><td>${esc(d.filename)}</td><td>${esc([...e.owners, ...e.parties.map((p) => p.name + " (" + p.role + ")")].join("; "))}</td><td>${esc(e.survey_numbers.join(", "))}</td><td>${esc(e.property_ids.join(", "))}</td><td>${esc(e.areas.map((a) => a.raw).join(", "))}</td></tr>`; }).join("");
  el.innerHTML = `<div class="card"><p>${esc(c.summary)}</p></div>
   <div class="card" style="margin-top:14px;overflow:auto"><h3>${esc(t("docs"))}</h3><table><thead><tr><th>${esc(t("th_doc"))}</th><th>${esc(t("th_names"))}</th><th>${esc(t("th_survey"))}</th><th>${esc(t("th_pid"))}</th><th>${esc(t("th_area"))}</th></tr></thead><tbody>${rows}</tbody></table></div>
   <div class="card" style="margin-top:14px"><h3>${esc(t("tab_compare"))}</h3>${c.findings.length ? `<table><tbody>${c.findings.map((f) => `<tr><td>${esc(f.field)}</td><td class="small">${esc(f.documents.join(" ↔ "))}</td><td>${esc(f.detail)}</td><td><span class="pill ${esc(f.status)}">${esc(t("st_" + f.status))}</span></td></tr>`).join("")}</tbody></table>` : "—"}</div>
   <div class="card" style="margin-top:14px"><h3>${esc(t("missing_docs"))}</h3>${rep.missing_documents.length ? `<ul>${rep.missing_documents.map((m) => `<li>${esc(m.label)}</li>`).join("")}</ul>` : `<p class="muted">${esc(t("no_missing"))}</p>`}</div>`;
}

function paneReport(el, rep) {
  const id = S.cur.id;
  el.innerHTML = `<div class="card"><h3>${esc(rep.title)}</h3><p>${esc(rep.summary)}</p>${stepsList(rep)}
    <div class="row"><button class="btn" data-dl="report.html">${esc(t("dl_html"))}</button>
    ${rep.language === "en" ? `<button class="btn ghost" data-dl="report.pdf">${esc(t("dl_pdf"))}</button>` : ""}
    <button class="btn ghost" data-dl="report.json">${esc(t("dl_json"))}</button></div></div>
    <div class="card" style="margin-top:14px"><h3>${esc(t("legal_refs"))}</h3>${rep.legal_references.map((h) => `<details><summary>${esc(h.title)} — ${esc(h.law)} ${esc(h.section)}</summary><p>${esc(h.text)}</p>${h.source_url ? `<a href="${esc(h.source_url)}" target="_blank" rel="noopener noreferrer">${esc(h.source_url)}</a>` : ""}</details>`).join("")}<p class="small muted">KB ${esc(rep.kb_version)}</p></div>
    <div class="card" style="margin-top:14px"><h3>${esc(t("trace"))}</h3><div class="small muted">${rep.agent_trace.map((x) => `${esc(x.agent)} → ${esc(x.tool)} (${x.ms} ms)`).join("<br>")}</div></div>
    <div class="notice" style="margin-top:14px">${esc(rep.disclaimer)}</div>`;
  el.querySelectorAll("[data-dl]").forEach((b) => b.onclick = async () => {
    try {
      const r = await api(`/analyses/${id}/${b.dataset.dl}`, { raw: true });
      const url = URL.createObjectURL(await r.blob()); const a = document.createElement("a");
      a.href = url; a.download = `signsure-report-${id}.${b.dataset.dl.split(".")[1]}`; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1500);
    } catch (e) { toast(e.message); }
  });
}

async function assistant() {
  let docs = []; try { docs = await api("/documents"); } catch (e) { /* scope list is optional */ }
  if (route().name !== "assistant") return;
  let hist = []; try { hist = JSON.parse(localStorage.getItem("ss_hist") || "[]"); } catch (e) { hist = []; }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const VL = { en: "en-IN", hi: "hi-IN", mr: "mr-IN" };
  app.innerHTML = `<div class="wrap section" style="max-width:860px"><h2>${esc(t("ask"))}</h2><p class="muted">${esc(t("assistant_sub"))}</p>
   <details class="card" style="margin-bottom:10px"><summary><b>${esc(t("scope_docs"))}</b> <span class="muted small" id="scn"></span></summary>
    <div class="row small" style="margin:8px 0"><button class="btn ghost" type="button" id="sa">${esc(t("select_all"))}</button><button class="btn ghost" type="button" id="sn">${esc(t("select_none"))}</button></div>
    <div id="dl" style="max-height:180px;overflow:auto">${docs.length ? docs.map((d) => `<label style="display:block;margin:4px 0"><input type="checkbox" class="dc" value="${d.id}" checked> ${esc(d.filename)} <span class="muted small">· ${esc(d.analysis || "")}${d.pages ? " · " + d.pages + " p" : ""}</span></label>`).join("") : `<span class="muted small">${esc(t("no_docs_yet"))}</span>`}</div></details>
   <div class="row"><select class="sm" id="as"><option value=""></option>${S.meta.states.map((s) => `<option>${esc(s)}</option>`).join("")}</select>
   <select class="sm" id="al">${Object.entries(S.meta.languages).map(([k, v]) => `<option value="${k}" ${S.ui === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select>
   <label class="small muted" for="ms">${esc(t("min_score"))}: <b id="msv">20</b>%</label><input type="range" id="ms" min="0" max="80" value="20" style="width:130px"></div>
   <div class="chat" id="chat" aria-live="polite"></div>
   <div class="row small" id="hist" style="margin:6px 0">${hist.length ? `<span class="muted">${esc(t("hist"))}:</span>` + hist.map((h, k) => `<button type="button" class="btn ghost hq" data-k="${k}" style="padding:2px 10px">${esc(h.length > 42 ? h.slice(0, 42) + "…" : h)}</button>`).join("") : ""}</div>
   <form class="row" id="qf" style="flex-wrap:nowrap"><input id="q" type="text" maxlength="600" placeholder="${esc(t("ask_ph"))}" required>${SR ? `<button class="btn ghost" type="button" id="mic" title="${esc(t("mic"))}" aria-label="${esc(t("mic"))}">🎤</button>` : ""}<button class="btn">${esc(t("send"))}</button></form></div>`;
  const ids = () => [...document.querySelectorAll(".dc")].filter((c) => c.checked).map((c) => Number(c.value));
  const cnt = () => { const n = document.querySelectorAll(".dc").length; $("#scn").textContent = n ? `(${ids().length}/${n})` : ""; };
  cnt(); document.querySelectorAll(".dc").forEach((c) => c.onchange = cnt);
  $("#sa").onclick = () => { document.querySelectorAll(".dc").forEach((c) => c.checked = true); cnt(); };
  $("#sn").onclick = () => { document.querySelectorAll(".dc").forEach((c) => c.checked = false); cnt(); };
  $("#ms").oninput = (e) => { $("#msv").textContent = e.target.value; };
  document.querySelectorAll(".hq").forEach((b) => b.onclick = () => { $("#q").value = hist[Number(b.dataset.k)]; $("#q").focus(); });
  if (SR && $("#mic")) {
    $("#mic").onclick = () => {
      const r = new SR(); r.lang = VL[$("#al").value] || "en-IN"; r.interimResults = false;
      $("#mic").textContent = "⏺"; r.onresult = (ev) => { $("#q").value = ev.results[0][0].transcript; };
      r.onend = () => { $("#mic").textContent = "🎤"; }; r.onerror = () => { $("#mic").textContent = "🎤"; };
      try { r.start(); } catch (e) { $("#mic").textContent = "🎤"; }
    };
  }
  const openDoc = async (id, page) => {
    const w = window.open("", "_blank");
    try {
      const r = await api(`/documents/${id}/file`, { raw: true }); const url = URL.createObjectURL(await r.blob());
      if (w) w.location.href = url + (page ? `#page=${page}` : ""); setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (e) { if (w) w.close(); toast(e.message); }
  };
  const loc = (d) => [d.page ? `${t("page")} ${d.page}` : "", d.para || ""].filter(Boolean).join(" · ");
  const draw = () => {
    $("#chat").innerHTML = S.chat.map((m) => m.q ? `<div class="msg q">${esc(m.q)}</div>` : `<div class="msg a" style="white-space:pre-wrap">${esc(m.a)}${m.low ? `<div class="cite"><b>${esc(t("low_conf"))}</b></div>` : ""}${m.docs && m.docs.length ? `<div class="cite"><b>${esc(t("doc_sources"))}:</b><br>${m.docs.map((d) => `[${d.n}] <b>${esc(d.filename)}</b>${loc(d) ? " (" + esc(loc(d)) + ")" : ""} <a href="#" class="od" data-id="${d.doc_id}" data-p="${d.page || ""}">${esc(t("open_pdf"))}</a><br><i>“${esc(d.quote)}”</i>${d.verified === false ? ` <span class="muted small">(${esc(t("quote_unverified"))})</span>` : ""}`).join("<br>")}</div>` : ""}${m.res && m.res.length ? `<details class="cite"><summary>${esc(t("ranked"))} (${m.res.length})</summary>${m.res.map((d) => `#${d.rank} · ${Math.round(d.score * 100)}% · <b>${esc(d.filename)}</b> (${esc(loc(d))}) <a href="#" class="od" data-id="${d.doc_id}" data-p="${d.page || ""}">${esc(t("open_pdf"))}</a><br>${esc(d.text)}`).join("<hr>")}</details>` : ""}${m.cites && m.cites.length ? `<div class="cite"><b>${esc(t("sources"))}:</b><br>${m.cites.map((c) => `[${c.n}] ${esc(c.title)} — ${esc(c.law)} ${esc(c.section)}${c.source_url ? ` · <a href="${esc(c.source_url)}" target="_blank" rel="noopener noreferrer">link</a>` : ""}`).join("<br>")}</div>` : ""}${m.hint ? `<div class="cite">💡 ${esc(m.hint)}</div>` : ""}<div class="cite">${esc(m.note || "")}${m.engine && m.engine !== "template" ? ` · ${esc(m.engine)}` : ""}</div></div>`).join("");
    document.querySelectorAll(".od").forEach((l) => l.onclick = (e) => { e.preventDefault(); openDoc(l.dataset.id, l.dataset.p); });
  };
  draw();
  let busy = false;
  $("#qf").onsubmit = async (e) => {
    e.preventDefault(); if (busy) return; const q = $("#q").value.trim(); if (!q) return; $("#q").value = "";
    busy = true; const send = $("#qf button.btn:not(.ghost)"); send.disabled = true;
    try { hist = [q, ...hist.filter((x) => x !== q)].slice(0, 6); localStorage.setItem("ss_hist", JSON.stringify(hist)); } catch (er) { /* storage optional */ }
    const turns = S.chat.filter((m) => m.q || (m.a && m.a !== "…")).slice(-6).map((m) => m.q ? { role: "user", text: m.q } : { role: "assistant", text: m.a });
    S.chat.push({ q }); const slot = { a: "…" }; S.chat.push(slot); draw();
    const all = document.querySelectorAll(".dc").length, sel = ids();
    try {
      const r = await api("/assistant", { method: "POST", json: { question: q, language: $("#al").value, state: $("#as").value || null, min_score: Number($("#ms").value) / 100, top_k: 5, history: turns, document_ids: all && sel.length < all ? (sel.length ? sel : [0]) : null } });
      Object.assign(slot, { a: r.answer, cites: r.citations, docs: r.doc_sources, res: r.results, low: r.low_confidence, engine: r.engine, note: r.note, hint: r.llm_hint });
    } catch (er) { slot.a = er.message; }
    busy = false; send.disabled = false; draw(); $("#chat").scrollTop = $("#chat").scrollHeight;
  };
}

function profile() {
  const u = S.user;
  app.innerHTML = `<div class="wrap section" style="max-width:520px"><h2>${esc(t("profile_title"))}</h2><form class="card" id="pf">
    <div class="field"><label>${esc(t("email"))}</label><input type="text" value="${esc(u.email)}" disabled></div>
    <div class="field"><label for="pn">${esc(t("name"))}</label><input id="pn" type="text" value="${esc(u.name)}" required minlength="2"></div>
    <div class="field"><label for="pl">${esc(t("pref_lang"))}</label><select id="pl">${Object.entries(S.meta.languages).map(([k, v]) => `<option value="${k}" ${u.preferred_language === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></div>
    <div class="err" id="err"></div><button class="btn">${esc(t("save"))}</button></form></div>`;
  $("#pf").onsubmit = async (e) => {
    e.preventDefault();
    try { S.user = await api("/auth/me", { method: "PUT", json: { name: $("#pn").value, preferred_language: $("#pl").value } }); S.ui = S.user.preferred_language; localStorage.setItem("ss_ui", S.ui); toast(t("saved")); renderTop(); }
    catch (er) { $("#err").textContent = er.message; }
  };
}

window.addEventListener("hashchange", render);
document.documentElement.lang = S.ui;
render();
})();
