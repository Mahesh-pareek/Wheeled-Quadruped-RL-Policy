// DriveLab evaluation page: start evaluations on a policy, follow them, open their reports.
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let info = null, tests = [], logRun = null, testsFor = null;

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  return r.headers.get("content-type")?.includes("json") ? r.json() : r.text();
}

function fmtMin(m) { return m < 90 ? `~${Math.round(m)} min` : `~${(m / 60).toFixed(1)} h`; }
function fmtTime(t) { return t ? new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "-"; }

async function loadTests() {
  const w = Math.max(1, +$("workers").value || 1);
  if (testsFor === w) return;
  testsFor = w;
  tests = await api(`/evalapi/tests?workers=${w}`);
  const box = $("tests");
  box.innerHTML = "";
  for (const t of tests) {
    const big = t.key === "full";
    const card = document.createElement("div");
    card.className = "card" + (big ? " big" : "");
    card.innerHTML = `<h3>${esc(t.title)}</h3><p>${esc(t.what)}</p><div class="sizes"></div>`;
    for (const [size, s] of Object.entries(t.sizes)) {
      const gb = s.runs * (info?.mb_per_run || 0.45) / 1000;
      const b = document.createElement("button");
      if (size === "full" || big) b.className = "primary";
      b.innerHTML = `<b>Run</b><span>${s.runs} runs · ${fmtMin(s.minutes)}</span>`;
      b.title = `Run "${t.title}" (${size}) on the policy above`;
      b.onclick = () => start(t, size, s, gb);
      card.querySelector(".sizes").appendChild(b);
    }
    box.appendChild(card);
  }
}

async function start(t, size, s, gb) {
  if (info && gb > info.free_gb - 0.5 && !confirm(`This run needs about ${gb.toFixed(1)} GB while it builds its report, and ${info.free_gb} GB is free. Start anyway?`)) return;
  if (s.minutes > 30 && !confirm(`"${t.title}" (${size}) takes ${fmtMin(s.minutes)} on ${$("workers").value} workers. Start it?`)) return;
  const r = await api("/evalapi/start", { test: t.key, size, workers: +$("workers").value, policy: $("policy").value.trim(),
                                         name: $("name").value.trim(), keep_data: $("keep").checked });
  if (!r.ok) alert(r.error || "could not start");
  refresh();
}

function stateOf(r) { return r.state || "running"; }

function runRow(r) {
  const st = stateOf(r), pct = r.total ? Math.min(100, 100 * (r.done || 0) / r.total) : 0;
  const link = r.has_report ? `<a href="/evalout/${encodeURIComponent(r.run)}/REPORT.html" target="_blank"><b>Open report</b></a>` : "";
  const acts = [link,
    st === "running" ? `<button class="danger" data-stop="${esc(r.run)}">Stop</button>` : "",
    `<button data-log="${esc(r.run)}">Log</button>`,
    ["stopped", "interrupted", "failed"].includes(st) ? `<button data-resume="${esc(r.run)}">Resume</button>` : "",
    st !== "running" ? `<button class="danger" data-del="${esc(r.run)}">Delete</button>` : ""].join(" ");
  return `<tr><td><b>${esc(r.title || r.test)}</b> · ${esc(r.size)}<br><span class="note">${esc(r.name)} · ${fmtTime(r.started)}</span></td>
    <td><span class="pill ${st}">${st}</span><br><span class="note">${esc(r.stage || "")}</span></td>
    <td class="num">${r.done || 0} / ${r.total || "?"}<div class="bar"><i style="width:${pct}%"></i></div>${r.minutes ? `${r.minutes} min` : ""}</td>
    <td class="actions">${acts}${r.error && st !== "finished" ? `<div class="note warn">${esc(r.error)}</div>` : ""}</td></tr>`;
}

async function refresh() {
  info = await api("/evalapi/info");
  $("hPolicy").textContent = info.policy;
  $("hDisk").textContent = `${info.free_gb} GB`;
  $("hCpu").textContent = info.cpus;
  if (!$("policy").value) $("policy").value = info.policy;
  $("busy").innerHTML = info.busy ? (info.paused ? "<span class='warn'>paused</span> · " : "") +
    `<button id="btnPause">${info.paused ? "Resume" : "Pause"}</button>` : "idle";
  if (info.busy) $("btnPause").onclick = async () => { await api("/evalapi/pause", { on: !info.paused }); refresh(); };
  const runs = await api("/evalapi/runs");
  const live = runs.filter((r) => stateOf(r) === "running");
  $("queue").innerHTML = (live.length || info.queue.length)
    ? "<table>" + live.map(runRow).join("") + info.queue.map((q, i) =>
        `<tr><td><b>${esc(q.test)}</b> · ${esc(q.size)}<br><span class="note">${esc(q.name || q.policy)}</span></td><td><span class="pill queued">queued</span></td>
         <td></td><td class="actions"><button data-unq="${i}">Remove</button></td></tr>`).join("") + "</table>"
    : "<p class='note'>Nothing running.</p>";
  const old = runs.filter((r) => stateOf(r) !== "running");
  $("runs").innerHTML = old.length
    ? "<table><tr><th>Evaluation</th><th>State</th><th>Runs</th><th></th></tr>" + old.map(runRow).join("") + "</table>"
    : "<p class='note'>No evaluations yet.</p>";
  if (logRun) {
    $("log").hidden = false;
    $("log").textContent = `${logRun}\n\n` + await api(`/evalapi/log?run=${encodeURIComponent(logRun)}`);
  }
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.stop && confirm("Stop this evaluation? Its runs so far are kept, but no report is built.")) await api("/evalapi/stop", { run: b.dataset.stop });
  if (b.dataset.del && confirm("Delete this evaluation and its report from the laptop?")) await api("/evalapi/delete", { run: b.dataset.del });
  if (b.dataset.unq) await api("/evalapi/unqueue", { i: +b.dataset.unq });
  if (b.dataset.resume) await api("/evalapi/start", { resume: b.dataset.resume, workers: +$("workers").value });
  if (b.dataset.log) logRun = logRun === b.dataset.log ? null : b.dataset.log, $("log").hidden = !logRun;
  refresh();
});
$("workers").addEventListener("change", loadTests);

(async function boot() {
  await refresh();
  $("workers").value = Math.max(1, Math.min(5, Math.floor((info.cpus || 4) / 2) - 1));
  await loadTests();
  setInterval(refresh, 3000);
})();
