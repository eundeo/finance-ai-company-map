import { statusLine } from "../map/views.js";

function element(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text ?? "미확인";
  return el;
}

function external(url, label) {
  if (!url?.startsWith("https://")) return element("span", "링크 확인 필요");
  const link = element("a", label + " ↗");
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

export function eventPanel(panel, sources) {
  const heading = element("h2", "이벤트 출처");
  heading.id = "panelTitle";
  panel.replaceChildren(heading, element("p", "기업을 선택하면 HBM 사업과 관련된 공시 근거를 확인할 수 있습니다."));
  for (const doc of sources) {
    const row = element("div", "");
    row.className = "source";
    row.append(external(doc.url, doc.provider + " · " + doc.type),
      element("p", "공개일 " + (doc.published_on ?? "미확인")));
    // 2026-12-19 검증 시 게재처에서 HTTP 403을 반환했다.
    if (doc.id === "reuters") row.append(element("strong", "링크 확인 필요"));
    panel.append(row);
  }
}

function citation({ evidence, doc }) {
  const block = element("section", "");
  block.dataset.evidence = evidence.id;
  block.append(element("h3", "원문 검색 문구"), element("blockquote", evidence.original_text),
    element("p", evidence.location),
    element("small", `${doc.provider} · ${doc.type} · 공개일 ${doc.published_on ?? "미확인"}`));
  const links = element("div", "");
  links.className = "links";
  links.append(external(evidence.location_url, "해당 절 열기"), external(doc.url, "공시 전체"));
  block.append(links);
  return block;
}

export function evidencePanel(panel, { relation, company, citations }, reset, expanded) {
  panel.replaceChildren(document.querySelector("#detail").content.cloneNode(true));
  panel.querySelector("#panelTitle").textContent = company.name;
  panel.querySelector("#close").href = reset;
  panel.querySelector("#status").append(statusLine(relation.status));
  panel.querySelector("details").open = expanded;
  panel.querySelector("#companyInfo").textContent =
    `DART ${company.id} · 종목코드 ${company.stock_code ?? "미확인"} · 사명 이력 ${company.name_history ?? "미확인"}`;
  panel.querySelector("#reason").textContent = relation.description;
  panel.querySelector("#citations").append(...citations.map(citation));
  if (relation.open_question) panel.querySelector(".caution").append(element("p", relation.open_question));
}
