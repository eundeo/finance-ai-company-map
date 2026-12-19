export function element(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text ?? "미확인";
  return el;
}

export function external(url, label) {
  if (!url?.startsWith("https://")) return element("span", "링크 확인 필요");
  const link = element("a", label + " ↗");
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}
