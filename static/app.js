const RESULTS = ["", "Pass", "Fail", "Pending", "N/A", "Block"];
const HOT = ["Ready to Test", "Ready to QA"];
const META = new Set(["TC ID", "Domain", "Section", "Component", "Feature"]);  // toggle-able columns
const NARROW = new Set(["Priority", "TC ID"]);  // short-value columns kept tight
const GROUPABLE = ["Domain", "Section", "Component", "Feature", "Priority"];    // Group-by options
const GROUP_COLORS = ["#eef4ff", "#eafaf1", "#fff4e8", "#fdeef6", "#f2eefe", "#eafcfb", "#fbf6e6"];
const PROGRESS_PLATFORMS = ["iOS", "Android", "Web", "moWeb"];   // progress bars (BE 제외)

let state = { feature: null, data: null };
let groupKey = localStorage.getItem("qa_group") || "";

const key = (tcId, p) => `${tcId}|${p}`;
const resClass = r => "res-" + (r || "").replace(/[^a-z0-9]/gi, "-");

async function loadFeatures() {
  const { features } = await (await fetch("/api/features")).json();
  const sel = document.getElementById("feature-select");
  sel.innerHTML = features.map(f => `<option>${f}</option>`).join("");
  if (features.length) {
    const saved = localStorage.getItem("qa_feature");
    state.feature = features.includes(saved) ? saved : features[0];
    sel.value = state.feature;
    await loadTCs();
  }
}

async function loadTCs() {
  state.data = await (await fetch(`/api/tc?feature=${encodeURIComponent(state.feature)}`)).json();
  const banner = document.getElementById("error-banner");
  if (state.data.error) {
    banner.textContent = state.data.error;
    banner.classList.remove("hidden");
  } else {
    banner.classList.add("hidden");
  }
  populateGroupOptions();
  render();
}

function populateGroupOptions() {
  const sel = document.getElementById("group-select");
  const cols = (state.data.tc_columns || []);
  const opts = ["없음", ...GROUPABLE.filter(c => cols.includes(c))];
  sel.innerHTML = opts.map(o => {
    const v = o === "없음" ? "" : o;
    return `<option value="${v}" ${v === groupKey ? "selected" : ""}>${o}</option>`;
  }).join("");
}

function render() {
  const d = state.data;
  const thead = document.querySelector("#tc-table thead");
  const tbody = document.querySelector("#tc-table tbody");

  const tcClass = c => [META.has(c) ? "col-meta" : "", NARROW.has(c) ? "narrow-col" : ""].join(" ").trim();
  thead.innerHTML = "<tr>" +
    d.tc_columns.map(c => `<th class="${tcClass(c)}">${c}</th>`).join("") +
    d.platforms.map(p => `<th class="plat-col plat-${p.toLowerCase()}">${p}</th>`).join("") + "</tr>";

  const gi = groupKey ? d.tc_columns.indexOf(groupKey) : -1;
  let rows = d.rows;
  if (gi >= 0) {
    rows = d.rows.map((r, i) => [r, i]).sort((a, b) => {
      const va = a[0].cells[gi] || "", vb = b[0].cells[gi] || "";
      return va < vb ? -1 : va > vb ? 1 : a[1] - b[1];   // stable sort by group value
    }).map(x => x[0]);
  }

  const colorMap = {};
  let colorN = 0;
  const tint = row => {
    if (gi < 0) return "";
    const v = row.cells[gi] || "";
    if (!(v in colorMap)) colorMap[v] = colorN++;
    return ` style="background:${GROUP_COLORS[colorMap[v] % GROUP_COLORS.length]}"`;
  };

  tbody.innerHTML = rows.map(r => {
    const tcCells = r.cells.map((c, i) =>
      `<td class="tc-cell ${tcClass(d.tc_columns[i])}">${escape(c)}</td>`).join("");
    const platCells = d.platforms.map(p => cellHtml(r.tc_id, r.row, p)).join("");
    return `<tr${tint(r)}>${tcCells}${platCells}</tr>`;
  }).join("");
}

// Per-platform progress: 완료(Pass+Fail+Block) / applicable(N/A 제외). Pending("" 또는 Pending)만 미완료.
// 계산 범위 = feature 전체 TC (현재 필터/그룹과 무관). 진행률 버튼 클릭 시 모달로 렌더.
function renderProgress() {
  const d = state.data;
  const el = document.getElementById("progress-body");
  if (!d || !d.rows || !d.rows.length) { el.innerHTML = `<div class="prog-note">표시할 TC가 없습니다.</div>`; return; }
  const plats = PROGRESS_PLATFORMS.filter(p => (d.platforms || []).includes(p));
  const pct = (n, t) => (n / t * 100).toFixed(2) + "%";
  const rowsHtml = plats.map(p => {
    let pass = 0, fail = 0, block = 0, pending = 0, applicable = 0;
    for (const r of d.rows) {
      const v = d.results[key(r.tc_id, p)] || "";
      if (v === "N/A") continue;
      applicable++;
      if (v === "Pass") pass++;
      else if (v === "Fail") fail++;
      else if (v === "Block") block++;
      else pending++;                       // "" or "Pending"
    }
    if (!applicable) {
      return `<div class="prog-row"><div class="prog-line1"><span class="prog-plat">${p}</span>
        <div class="prog-bar prog-empty"></div>
        <span class="prog-pct muted">–</span></div>
        <div class="prog-counts muted">해당 TC 없음</div></div>`;
    }
    const done = pass + fail + block;
    const done_pct = Math.round(done / applicable * 100);
    const passRate = (pass + fail) ? Math.round(pass / (pass + fail) * 100) + "%" : "–";
    return `<div class="prog-row">
      <div class="prog-line1">
        <span class="prog-plat">${p}</span>
        <div class="prog-bar" title="Pass ${pass} · Fail ${fail} · Block ${block} · Pending ${pending}">
          <span class="seg seg-pass" style="width:${pct(pass, applicable)}"></span>
          <span class="seg seg-fail" style="width:${pct(fail, applicable)}"></span>
          <span class="seg seg-block" style="width:${pct(block, applicable)}"></span>
        </div>
        <span class="prog-pct">진행 ${done_pct}% <em>(${done}/${applicable})</em></span>
      </div>
      <div class="prog-counts">
        <b class="c-pass">Pass ${pass}</b> · <b class="c-fail">Fail ${fail}</b> ·
        <b class="c-block">Block ${block}</b> · <span class="c-pend">Pending ${pending}</span>
        <span class="c-rate">Pass rate ${passRate}</span>
      </div>
    </div>`;
  }).join("");
  el.innerHTML = `<div class="prog-note">N/A 제외 · Pending만 미완료 · feature 전체 기준</div>${rowsHtml}`;
}

function openProgress() { renderProgress(); document.getElementById("progress-modal").classList.remove("hidden"); }
function closeProgress() { document.getElementById("progress-modal").classList.add("hidden"); }

function cellHtml(tcId, row, p) {
  const k = key(tcId, p);
  const result = state.data.results[k] || "";
  const tickets = state.data.tickets[k] || [];
  const opts = RESULTS.map(v => `<option ${v === result ? "selected" : ""}>${v}</option>`).join("");
  const chips = tickets.map(t => {
    const hot = HOT.includes(t.status) ? "status-hot" : "";
    return `<a class="ticket-chip ${hot}" href="${t.url}" target="_blank">${t.jira_key} · ${t.status || "?"}</a>`;
  }).join("");
  return `<td class="plat-col plat-${p.toLowerCase()}">
    <select class="result-select ${resClass(result)}" onchange="onResult('${tcId}', ${row}, '${p}', this.value)">${opts}</select>
    ${chips ? `<div class="cell-tickets">${chips}</div>` : ""}
    <span class="add-ticket" onclick="openModal('${tcId}', ${row}, '${p}')">+ ticket</span></td>`;
}

async function onResult(tcId, row, p, result) {
  const res = await (await fetch("/api/result", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ feature: state.feature, tc_id: tcId, row, platform: p, result })
  })).json();
  await loadTCs();
  if (res.open_modal) openModal(tcId, row, p);
}

let modalCtx = null;
async function openModal(tcId, row, p) {
  modalCtx = { tc_id: tcId, row, platform: p };
  const tc = state.data.rows.find(r => r.tc_id === tcId);
  const cols = state.data.tc_columns || [];
  const cell = name => { const i = cols.indexOf(name); return tc && i >= 0 ? tc.cells[i] : ""; };
  document.getElementById("modal-meta").innerHTML =
    `<div class="mm-tags"><span class="mm-plat">${escape(p)}</span></div>`;
  document.getElementById("m-title").value = cell("Title");   // 이슈 제목 (TC 제목으로 프리필, 수정 가능)
  document.getElementById("m-priority").value = "P2";          // 이슈 Priority 기본값 항상 P2 (수정 가능)
  document.getElementById("m-expected").value = cell("Expected result") || cell("Expected Result");  // Expected는 TC 값으로 프리필
  document.getElementById("m-actual").value = "";            // Actual은 직접 입력 (prefill 안 함)
  document.getElementById("m-files").value = "";
  summaryPrefix = "";
  updateSummaryPreview();
  document.getElementById("modal").classList.remove("hidden");
  // Steps(env·test account 포함 전체) + summary prefix를 서버에서 조합해 프리필 (편집해도 TC 원본 미변경)
  const pre = cell("Pre-condition") || cell("Precondition");
  const proc = cell("Procedure");
  const stepsEl = document.getElementById("m-steps");
  const fallback = (pre ? `* precondition : ${pre}\n\n` : "") + proc;
  stepsEl.value = "불러오는 중…";
  try {
    const fd = new FormData();
    fd.append("feature", state.feature);
    fd.append("platform", p);
    fd.append("precondition", pre);
    fd.append("procedure", proc);
    const j = await (await fetch("/api/ticket-preview", { method: "POST", body: fd })).json();
    stepsEl.value = j.steps || fallback;
    summaryPrefix = j.summary_prefix || "";
    updateSummaryPreview();
  } catch { stepsEl.value = fallback; }
}

// 최종 Jira summary 미리보기 = prefix([week][platform][squad][feature]) + 편집 중인 제목
let summaryPrefix = "";
function updateSummaryPreview() {
  const el = document.getElementById("m-summary-preview");
  if (!el) return;
  const title = document.getElementById("m-title").value;
  el.textContent = summaryPrefix ? `Jira 제목: ${summaryPrefix}${title}` : "";
}

function closeModal() { document.getElementById("modal").classList.add("hidden"); }

async function confirmTicket() {
  const tc = state.data.rows.find(r => r.tc_id === modalCtx.tc_id);
  const cols = state.data.tc_columns;
  const get = name => { const i = cols.indexOf(name); return i >= 0 ? tc.cells[i] : ""; };
  const fd = new FormData();
  fd.append("feature", state.feature);
  fd.append("tc_id", modalCtx.tc_id);
  fd.append("platform", modalCtx.platform);
  fd.append("expected", document.getElementById("m-expected").value);
  fd.append("actual", document.getElementById("m-actual").value);
  fd.append("title", document.getElementById("m-title").value);       // 편집된 이슈 제목 (TC 미변경)
  fd.append("steps", document.getElementById("m-steps").value);        // 편집된 Steps to Produce 본문 (TC 미변경)
  fd.append("precondition", get("Pre-condition") || get("Precondition"));  // 계정 헤더 감지용 원본 precondition
  fd.append("procedure", get("Procedure"));
  fd.append("priority", document.getElementById("m-priority").value || "P3");  // 편집된 이슈 Priority
  for (const f of document.getElementById("m-files").files) fd.append("files", f);
  const btn = document.getElementById("m-confirm");
  btn.disabled = true;
  const res = await fetch("/api/ticket", { method: "POST", body: fd });
  btn.disabled = false;
  if (!res.ok) { alert("Ticket creation failed"); return; }
  closeModal();
  await loadTCs();
}

function escape(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }

document.getElementById("feature-select").addEventListener("change", e => {
  state.feature = e.target.value;
  localStorage.setItem("qa_feature", state.feature);
  loadTCs();
});
document.getElementById("group-select").addEventListener("change", e => {
  groupKey = e.target.value;
  localStorage.setItem("qa_group", groupKey);
  render();
});
document.getElementById("progress-btn").addEventListener("click", openProgress);
document.getElementById("pm-close").addEventListener("click", closeProgress);
document.getElementById("progress-modal").addEventListener("click", e => {
  if (e.target.id === "progress-modal") closeProgress();   // click backdrop to close
});
document.getElementById("poll-btn").addEventListener("click", async () => {
  await fetch("/api/poll", { method: "POST" }); await loadTCs();
});

// Column visibility toggles (checked = show). All default hidden, persisted in localStorage.
function bindColToggle(checkboxId, hideClass, storeKey) {
  const chk = document.getElementById(checkboxId);
  const apply = () => document.getElementById("tc-table").classList.toggle(hideClass, !chk.checked);
  chk.checked = localStorage.getItem(storeKey) === "1";
  apply();
  chk.addEventListener("change", () => {
    localStorage.setItem(storeKey, chk.checked ? "1" : "0");
    apply();
  });
}
bindColToggle("toggle-meta", "hide-meta", "qa_show_meta");
bindColToggle("toggle-moweb", "hide-moweb", "qa_show_moweb");
bindColToggle("toggle-be", "hide-be", "qa_show_be");

document.getElementById("m-title").addEventListener("input", updateSummaryPreview);
document.getElementById("m-cancel").addEventListener("click", closeModal);
document.getElementById("m-confirm").addEventListener("click", confirmTicket);
loadFeatures();

// Client-side status polling: refresh ticket statuses every 5 min while this tab is open.
setInterval(async () => {
  const modalOpen = !document.getElementById("modal").classList.contains("hidden");
  if (document.hidden || modalOpen || !state.feature) return;
  const y = window.scrollY;
  await fetch("/api/poll", { method: "POST" });
  await loadTCs();
  window.scrollTo(0, y);
}, 5 * 60 * 1000);
