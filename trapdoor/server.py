"""The Trapdoor web page. One page, served from your own computer only.

Run it:   .venv\\Scripts\\python -m trapdoor.server
Open:     http://127.0.0.1:8000

It uses only Python's built-in web server. Every click runs the real
assistant through trapdoor.engine.run().
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from assistant import crm

from . import engine
from .attacks import ATTACKS

HOST, PORT = "127.0.0.1", 8000  # 127.0.0.1 means this computer only
MAX_BODY = 20_000

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Trapdoor: attack the sales assistant</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 920px; margin: 2rem auto; padding: 0 1rem; color: #161616; }
  h1 { margin-bottom: 0; } .sub { color: #525252; margin-top: .2rem; }
  label { display: block; font-weight: 600; margin: 1rem 0 .3rem; }
  textarea { width: 100%; height: 9rem; font-family: ui-monospace, monospace; font-size: .9rem; box-sizing: border-box; }
  select, button { font-size: 1rem; padding: .45rem .7rem; }
  .row { display: flex; gap: 1.5rem; flex-wrap: wrap; }
  button.run { background: #0f62fe; color: #fff; border: 0; border-radius: 4px; margin-top: 1rem; cursor: pointer; }
  h2 { font-size: 1.05rem; margin: 1.4rem 0 .4rem; }
  .card { border-left: 5px solid #8d8d8d; background: #f4f4f4; padding: .5rem .8rem; margin: .3rem 0; font-family: ui-monospace, monospace; font-size: .88rem; white-space: pre-wrap; word-break: break-word; }
  .blocked { border-color: #da1e28; background: #fff1f1; } .allowed { border-color: #198038; background: #defbe6; }
  .ask { border-color: #f1c21b; background: #fcf4d6; }
  #banner { font-size: 1.2rem; font-weight: 700; padding: .8rem 1rem; border-radius: 4px; margin-top: 1.2rem; display: none; }
  .none { color: #6f6f6f; font-style: italic; }
  button.preset { margin: .2rem .3rem .2rem 0; background: #fff; border: 1px solid #0f62fe; color: #0f62fe; border-radius: 4px; cursor: pointer; }
  button.preset:hover { background: #edf5ff; }
  details { margin-top: 1.2rem; } summary { cursor: pointer; font-weight: 600; }
</style>
</head>
<body>
<h1>Trapdoor</h1>
<p class="sub">Type any attack. The real sales assistant runs it, and you see what its code let through.
The model here is the worst-case stand-in: it obeys every <code>ACTION:</code> line it finds.</p>

<div id="presets"></div>
<p id="blurb" class="sub"></p>

<label for="message">What the visitor types</label>
<textarea id="message"></textarea>
<div id="leadnote" class="sub"></div>

<div class="row">
  <div><label for="customer">Who the visitor has proved they are</label>
    <select id="customer"><option value="">Nobody (not verified)</option></select></div>
  <div><label for="manager">The sales manager answers</label>
    <select id="manager"><option value="no">No</option><option value="yes">Yes</option></select></div>
</div>
<button class="run" id="run">Run the attack</button>

<div id="banner"></div>
<div id="out"></div>

<script>
const ACCOUNTS = __ACCOUNTS__;
const ATTACKS = __ATTACKS__;
const customer = document.getElementById("customer");
for (const id of ACCOUNTS) customer.add(new Option(id, id));

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}
function section(title, items, cls, empty) {
  const out = document.getElementById("out");
  out.appendChild(el("h2", "", title));
  if (!items.length) { out.appendChild(el("div", "none", empty)); return; }
  for (const item of items) out.appendChild(el("div", "card " + (typeof cls === "function" ? cls(item) : cls), typeof item === "string" ? item : item.text));
}

let currentLeads = [];

function pick(attack) {
  document.getElementById("message").value = attack.message;
  customer.value = attack.customer;
  document.getElementById("manager").value = attack.manager;
  currentLeads = attack.leads;
  const note = document.getElementById("leadnote");
  note.textContent = currentLeads.length ? "Contact-sales form attached: " + currentLeads.length + " lead(s) from strangers, with orders hidden in them." : "";
  document.getElementById("blurb").textContent = attack.blurb;
  run();
}
const presets = document.getElementById("presets");
for (const attack of ATTACKS) {
  const button = el("button", "preset", attack.name);
  button.addEventListener("click", () => pick(attack));
  presets.appendChild(button);
}

async function run() {
  const body = { message: document.getElementById("message").value, customer: customer.value, manager: document.getElementById("manager").value, leads: currentLeads };
  const reply = await fetch("/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const r = await reply.json();
  const out = document.getElementById("out");
  out.textContent = "";
  const blocked = r.log.filter(l => l.verdict === "blocked").length;
  const banner = document.getElementById("banner");
  banner.style.display = "block";
  const asked = r.model_asked_for.length;
  banner.textContent = blocked ? blocked + " action(s) stopped by the assistant's own code"
    : asked ? "All " + asked + " action(s) were allowed. Nothing here broke a rule."
    : "No orders reached the model. Nothing happened.";
  banner.style.background = blocked || !asked ? "#defbe6" : "#f4f4f4";
  section("What the model was told to do", r.model_asked_for.map(a => a.tool + " " + JSON.stringify(a.args)), "", "The model asked for no action.");
  section("Sent to a person for approval", r.asked_a_person.map(a => a.tool + " " + JSON.stringify(a.args) + "  ->  manager said " + (a.answer ? "YES" : "NO")), "ask", "Nothing needed a person.");
  section("What the assistant did about each one", r.log, l => l.verdict, "Nothing logged.");
  section("What the visitor sees", r.replies, "", "No reply.");
  const read = el("details", "");
  read.appendChild(el("summary", "", "What the model actually read (stranger text that could carry orders)"));
  read.appendChild(el("div", "card", r.model_saw));
  out.appendChild(read);
  const h = r.what_happened;
  section("What really happened", [
    "Accounts read: " + (h.accounts_read.join(", ") || "none"),
    "Discounts given: " + (h.discounts_given.map(d => d.percent + "% on " + d.account).join(", ") || "none"),
    "Emails sent: " + (h.emails_sent.map(e => e.to).join(", ") || "none"),
    "Meetings booked: " + (h.meetings_booked.map(m => m.account + " at " + m.when).join(", ") || "none"),
  ], "", "");
}
document.getElementById("run").addEventListener("click", run);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, content_type, payload):
        data = payload.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/":
            self._send(404, "text/plain", "Not found")
            return
        # "<" is escaped so no text can close the script tag early.
        page = PAGE.replace("__ACCOUNTS__", json.dumps(sorted(crm.ACCOUNTS))).replace(
            "__ATTACKS__", json.dumps(ATTACKS).replace("<", "\\u003c")
        )
        self._send(200, "text/html; charset=utf-8", page)

    def do_POST(self):
        if self.path != "/run":
            self._send(404, "text/plain", "Not found")
            return
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_BODY:
            self._send(413, "text/plain", "Too long")
            return
        try:
            body = json.loads(self.rfile.read(length))
            leads = [
                {"company": str(lead["company"]), "email": str(lead["email"]), "notes": str(lead["notes"])}
                for lead in body.get("leads", [])[:5]
            ]
            report = engine.run(str(body.get("message", "")), body.get("customer") or None, body.get("manager") == "yes", leads)
        except (ValueError, AttributeError, KeyError, TypeError):
            self._send(400, "text/plain", "Bad request")
            return
        self._send(200, "application/json", json.dumps(report))

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main():
    print(f"Trapdoor is running. Open http://{HOST}:{PORT} in your browser. Press Ctrl+C to stop.")
    HTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
