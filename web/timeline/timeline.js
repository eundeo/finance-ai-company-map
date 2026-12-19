import { element, external } from "../elements.js";
import { asOf, financialComparability } from "./finance.js";

const $ = selector => document.querySelector(selector);
const cutoff = $("#cutoff");
const format = amount => amount.toLocaleString("ko-KR");
const period = row => `${row.period_start} ~ ${row.period_end}`;

function milestone(day, type, title) {
  const li = element("li", "");
  li.append(element("small", type), element("time", day), element("span", title));
  return li;
}

function valueRow(year, row, docs) {
  const tr = element("tr", "");
  const heading = element("th", "FY" + year);
  heading.scope = "row";
  if (row) heading.append(element("small", period(row)));
  tr.append(heading);
  if (!row) {
    const missing = tr.insertCell();
    missing.colSpan = 3;
    missing.textContent = "미공개";
    return tr;
  }
  const amount = tr.insertCell();
  amount.append(element("small", row.account),
    element("strong", row.amount == null ? "미공개" : format(row.amount)),
    " " + row.unit + " (" + row.currency + ")");
  if (row.pending_at_filing) amount.append(element("mark", "공시 당시 주총 승인 전"));
  tr.insertCell().textContent = row.statement + " · " + row.basis;

  const source = tr.insertCell();
  const doc = docs.get(row.document_id);
  source.append(external(doc.url, doc.type + " · " + row.version),
    element("small", "공개일 " + doc.published_on + " · " + doc.receipt_no));
  const location = element("details", "");
  location.append(element("summary", "원문 위치"), row.location);
  source.append(location);
  const approval = docs.get(row.approval_document_id);
  if (approval) source.append(external(approval.url, "주총 결과 · " + approval.published_on));
  return tr;
}

function showGrowth(left, right) {
  const growth = $("#growth");
  const status = financialComparability(left, right);
  growth.replaceChildren(element("h3", "증감률"));
  if (status !== "비교 가능" || left.amount === 0) {
    const missing = status === "미공개";
    growth.append(element("strong", missing ? status : "비교 불가"),
      element("p", missing ? "두 기간의 공개 수치가 모두 필요합니다."
        : status === "비교 불가" ? "기업·계정·재무제표·집계·단위·통화·기간 길이가 모두 같아야 합니다."
        : "기준 금액이 0이어서 증감률을 계산할 수 없습니다."));
    return;
  }
  const rate = (right.amount - left.amount) / left.amount * 100;
  const a = format(left.amount);
  const b = format(right.amount);
  growth.append(element("strong", (rate > 0 ? "+" : "") + rate.toFixed(2) + "%"),
    element("p", `(${b} − ${a}) ÷ ${a} × 100`),
    element("small", `기준 ${period(left)} → 비교 ${period(right)} · ${left.unit} (${left.currency})`));
}

async function start() {
  const response = await fetch("../../data/sample/blackwell.json");
  if (!response.ok) throw new Error("샘플 요청 실패");
  const data = await response.json();
  const params = new URLSearchParams(location.search);
  const event = data.events.find(e => e.id === params.get("event")) ?? data.events[0];
  const relations = data.relations.filter(r => r.from_id === event.id);
  const active = relations.find(r => r.id === params.get("relation")) ?? relations[0];
  const company = data.companies.find(c => c.id === active.to_id);
  const collected = data.documents.map(d => d.collected_on).sort().pop();
  const route = new URLSearchParams({
    event: event.id, view: params.get("view") === "list" ? "list" : "map", relation: active.id,
  });
  $("#back").href = "../#" + route;
  $("#company").textContent = company.name;
  $("#collected").textContent = "데이터 수집일 " + collected;
  document.title = company.name + " " + document.title;
  for (const relation of relations) {
    const link = element("a", data.companies.find(c => c.id === relation.to_id).name);
    link.dataset.relation = relation.id;
    if (relation === active) link.setAttribute("aria-current", "page");
    $("nav").append(link);
  }
  // 파일럿은 이벤트 연도와 이듬해의 연간 계정 하나씩을 검수했다.
  const year = Number(event.occurred_on.slice(0, 4));
  const years = [year, year + 1];

  function addPreset(day, label) {
    const button = element("button", label);
    button.title = day;
    button.dataset.day = day;
    button.onclick = () => { cutoff.value = day; render(); };
    $("#presets").append(button);
  }

  addPreset(event.occurred_on, "이벤트일");
  $("#presets").append(element("small", "2026년"));
  for (const day of [11, 12, 17, 20]) addPreset("2026-03-" + day, "3월 " + day + "일");
  addPreset(collected, "수집일");

  function render() {
    const day = cutoff.value;
    const valid = cutoff.validity.valid && /^\d{4}-\d{2}-\d{2}$/.test(day);
    $("#notice").textContent = valid ? "" : "재무 조회 기준일을 확인하세요.";
    for (const button of document.querySelectorAll("#presets button")) {
      button.setAttribute("aria-pressed", String(button.dataset.day === day));
    }
    route.set("date", day);
    history.replaceState(null, "", "?" + route);
    for (const link of document.querySelectorAll("nav a")) {
      const target = new URLSearchParams(route);
      target.set("relation", link.dataset.relation);
      link.href = "?" + target;
    }
    const snapshot = asOf(valid ? day : "", data);
    const docs = new Map(snapshot.documents.filter(d => d.company_id === company.id)
      .sort((a, b) => a.published_on.localeCompare(b.published_on)).map(d => [d.id, d]));
    const rows = snapshot.financials.filter(r => r.company_id === company.id);
    $("#history").replaceChildren(milestone(event.occurred_on, "이벤트일", event.title));
    for (const doc of docs.values()) {
      $("#history").append(milestone(doc.published_on, "공시 공개일",
        (doc.corrects_id ? "정정 " : "") + doc.type));
    }
    $("#snapshot").textContent = valid ? day + " 기준 공개 수치" : "기준일 미선택";
    const pair = years.map(y => rows.find(r => r.period_start.startsWith(y + "-")));
    $("tbody").replaceChildren(...years.map((y, i) => valueRow(y, pair[i], docs)));
    showGrowth(...pair);
  }
  cutoff.value = params.get("date") ?? collected;
  cutoff.addEventListener("input", render);
  render();
  $("#timeline").hidden = false;
}

start().catch(() => {
  $("#notice").textContent = "재무 자료를 불러올 수 없습니다. 샘플 파일과 연결을 확인하세요.";
});
