import { companyList, treeMap } from "./map/views.js";
import { eventPanel, evidencePanel } from "./evidence/panel.js";

const $ = selector => document.querySelector(selector);
const narrow = matchMedia("(max-width: 660px)");
const picker = $("#event");
const panel = $("#panel");
const explore = $("#explore");
const notice = $("#notice");

function byId(items, id) {
  const item = items.find(item => item.id === id);
  if (!item) throw new Error("끊긴 참조");
  return item;
}

function resolveRows(data, event) {
  return data.relations.filter(r => r.from_id === event.id).map(relation => {
    const company = byId(data.companies, relation.to_id);
    const citations = relation.evidence_ids.map(id => {
      const evidence = byId(data.evidence, id);
      const doc = byId(data.documents, evidence.document_id);
      if (doc.company_id && doc.company_id !== company.id) throw new Error("기업 불일치");
      return { evidence, doc };
    });
    if (relation.status === "공시에서 확인" && !citations.length) throw new Error("근거 없음");
    return { relation, company, citations };
  });
}

function route(event, view, relation) {
  const params = new URLSearchParams({ event: event.id, view });
  if (relation) params.set("relation", relation.id);
  return "#" + params;
}

async function start() {
  const response = await fetch("../data/sample/blackwell.json");
  if (!response.ok) throw new Error("샘플 요청 실패");
  const data = await response.json();
  for (const event of data.events) picker.add(new Option(event.title, event.id));
  $("#asOf").textContent = "데이터 수집일 " + data.documents.map(d => d.collected_on).sort().pop();

  let previous;
  let opener;
  function render() {
    const params = new URLSearchParams(location.hash.slice(1));
    const event = data.events.find(e => e.id === params.get("event")) ?? data.events[0];
    const view = narrow.matches || !window.d3 || params.get("view") === "list" ? "list" : "map";
    const rows = resolveRows(data, event);
    const unknownEvent = params.has("event") && params.get("event") !== event.id;
    const active = unknownEvent ? undefined : rows.find(r => r.relation.id === params.get("relation"));
    const reset = route(event, view);
    const current = route(event, view, active?.relation);
    const invalid = unknownEvent ||
      (params.has("relation") && !active) || (params.has("view") && !["list", "map"].includes(params.get("view")));
    notice.textContent = invalid ? "선택 주소를 확인할 수 없어 가능한 항목만 표시합니다." : "";
    if (current !== location.hash) history.replaceState(null, "", current);
    picker.value = event.id;
    $("#date").textContent = event.type + " · " + event.occurred_on;
    $("#summary").textContent = event.description;
    $("#count").textContent = rows.length + "곳";
    $("nav").hidden = narrow.matches || !window.d3;
    for (const mode of ["map", "list"]) {
      const link = $("#" + mode);
      link.href = route(event, mode, active?.relation);
      link.setAttribute("aria-current", mode === view ? "page" : "false");
    }
    if (previous?.reset !== reset) {
      for (const row of rows) row.href = route(event, view, row.relation);
      explore.replaceChildren(view === "map" ? treeMap(event, rows, reset) : companyList(rows));
      $("#hint").textContent = view === "map"
        ? "연결선을 누르면 근거가 열립니다. 기업을 누르면 기업 정보도 펼쳐집니다."
        : "기업을 눌러 연결 이유와 공시 원문을 확인하세요.";
    }
    for (const link of explore.querySelectorAll("[data-id]")) {
      link.setAttribute("aria-current", String(link.dataset.id === active?.relation.id));
    }
    $("#app").hidden = false;
    if (active) {
      if (!opener?.isConnected || opener.dataset.id !== active.relation.id) opener = null;
      const expanded = opener?.matches(".chart .company") && opener.dataset.id === active.relation.id;
      evidencePanel(panel, active, reset, expanded);
      $("#timelineLink").href = "timeline/?" + current.slice(1);
      if (previous?.id !== active.relation.id || opener) {
        panel.focus({ preventScroll: true });
        if (window.innerWidth <= 1000) panel.scrollIntoView({ block: "start" });
      }
    } else {
      eventPanel(panel, event.source_ids.map(id => byId(data.documents, id)));
      if (previous?.id && previous.reset === reset) {
        const links = [...explore.querySelectorAll("[data-id]")];
        (opener ?? links.find(a => a.dataset.id === previous.id))?.focus();
      }
    }
    previous = { reset, id: active?.relation.id };
    if (!active) opener = null;
  }

  explore.addEventListener("click", e => {
    const link = e.target.closest("[data-id]");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey) return;
    opener = link;
    if (link.getAttribute("href") === location.hash) render();
  });
  picker.onchange = () => { location.hash = route(byId(data.events, picker.value), narrow.matches ? "list" : "map"); };
  window.addEventListener("keydown", e => {
    if (e.key === "Escape" && previous.id) location.hash = previous.reset;
  });
  window.addEventListener("hashchange", render);
  narrow.addEventListener("change", render);
  render();
}

start().catch(() => {
  $("#app").hidden = true;
  notice.textContent = "검수 데이터를 불러올 수 없습니다. 샘플 파일과 연결을 확인한 뒤 새로고침하세요.";
});
