// S2 검수 JSON 전용. 날짜는 YYYY-MM-DD이며 날짜 경계에 현지 시간대를 적용하지 않는다.
export function asOf(cutoff, data) {
  const documents = data.documents.filter(d => d.published_on && d.published_on <= cutoff);
  const published = new Set(documents.map(d => d.id));
  const replaced = new Set(documents.map(d => d.corrects_id));
  const financials = data.financials
    .filter(r => published.has(r.document_id) && !replaced.has(r.document_id))
    .map(r => ({
      ...r,
      approval_document_id: published.has(r.approval_document_id) ? r.approval_document_id : null,
    }));
  return { documents, financials };
}

function periodLength(row) {
  const start = new Date(row.period_start);
  const end = new Date(row.period_end);
  if (start > end) throw new Error("대상 기간 역전");
  const next = new Date(end.getTime() + 86400000);
  if (start.getUTCDate() === 1 && next.getUTCDate() === 1) {
    return (next.getUTCFullYear() - start.getUTCFullYear()) * 12
      + next.getUTCMonth() - start.getUTCMonth() + "개월";
  }
  return (next - start) / 86400000 + "일";
}

export function financialComparability(left, right) {
  if (left?.amount == null || right?.amount == null) return "미공개";
  const fields = ["company_id", "account", "statement", "basis", "unit", "currency"];
  if (fields.some(key => left[key] !== right[key]) || periodLength(left) !== periodLength(right)) {
    return "비교 불가";
  }
  return "비교 가능";
}
