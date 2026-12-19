const styles = new Map([
  ["공시에서 확인", "solid"],
  ["보도에서 언급", "dashed"],
  ["AI 후보·검토 필요", "dotted"],
  ["공개 자료로 확인 불가", "faint"],
]);

export function statusLine(status) {
  const label = document.createElement("span");
  label.className = "status " + styles.get(status);
  label.textContent = status;
  return label;
}

export function companyList(rows) {
  const list = document.createElement("ul");
  for (const { company, relation, href } of rows) {
    const li = document.createElement("li");
    const link = document.createElement("a");
    link.href = href;
    link.className = "company";
    link.dataset.id = relation.id;
    const name = document.createElement("strong");
    name.textContent = company.name;
    link.append(name, statusLine(relation.status));
    li.append(link);
    list.append(li);
  }
  return list;
}

function svg(tag, attrs, text) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  if (text) el.textContent = text;
  return el;
}

export function treeMap(event, rows, reset) {
  const height = Math.max(420, rows.length * 130);
  const chart = svg("svg", { viewBox: `0 0 640 ${height}`, role: "group",
    "aria-label": event.title + " 관계 지도", class: "chart" });
  // D3의 깊이 축을 가로로 배치한다. 이벤트와 기업 사이에 선 선택 영역을 둔다.
  const root = d3.tree().size([height, 250])(d3.hierarchy({ children: rows }));
  for (const { source, target } of root.links()) {
    const { company, relation, href } = target.data;
    const start = 190 + source.y;
    const end = 190 + target.y;
    const y = target.x;
    const path = `M${start} ${source.x} C260 ${source.x} 225 ${y} 305 ${y} H${end}`;
    const edge = svg("a", { href, "data-id": relation.id,
      class: "edge " + styles.get(relation.status),
      "aria-label": `${company.name} 관련 기업 · ${relation.status} 근거 열기` });
    edge.append(svg("path", { d: path, class: "wire", pathLength: 100 }),
      svg("path", { d: path, class: "hit" }),
      svg("rect", { x: 296, y: y - 16, width: 94, height: 32, rx: 16 }),
      svg("text", { x: 343, y: y + 5 }, "관련 기업"));
    const node = svg("a", { href, "data-id": relation.id, class: "company",
      "aria-label": company.name + " 기업 정보와 근거 펼치기" });
    node.append(svg("rect", { x: end, y: y - 44, width: 178, height: 88, rx: 14 }),
      svg("circle", { cx: end, cy: y, r: 5 }),
      svg("text", { x: end + 89, y: y - 5, class: "name" }, company.name),
      svg("text", { x: end + 89, y: y + 21 }, relation.status));
    chart.append(edge, node);
  }
  const origin = svg("a", { href: reset, class: "origin", "aria-label": event.title + " 출처 보기" });
  const words = event.title.split(" ");
  origin.append(svg("rect", { x: 20, y: root.x - 72, width: 170, height: 144, rx: 18 }),
    svg("text", { x: 105, y: root.x - 38 }, event.type),
    svg("text", { x: 105, y: root.x - 6, class: "name" }, words[0]),
    svg("text", { x: 105, y: root.x + 17, class: "name" }, words.slice(1).join(" ")),
    svg("text", { x: 105, y: root.x + 48 }, event.occurred_on));
  chart.append(origin);
  return chart;
}
