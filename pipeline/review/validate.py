"""저장소 루트에서 python -m pipeline.review.validate 로 검증한다."""

import json
from urllib.parse import parse_qs, urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from .finance import DATA, as_of, financial_comparability, load_sample

SCHEMA = json.loads((DATA / "schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
FILINGS = {"사업보고서", "정기주주총회 결과"}
COLLECTIONS = ("companies", "events", "documents", "evidence", "relations", "financials")


def matches_receipt(url, receipt):
    parts = urlsplit(url)
    return (parts.netloc == "dart.fss.or.kr"
            and parse_qs(parts.query).get("rcpNo") == [receipt])


def status_valid(rel, sources):
    review = rel["review"]
    result = review["result"]
    if result == "검수 전":
        if review["reviewed_on"] or review["reviewer"]:
            return False
    elif not (review["reviewed_on"] and review["reviewer"]):
        return False

    status = rel["status"]
    if result == "확인 불가":
        return (status == "공개 자료로 확인 불가" and not sources
                and bool(rel["open_question"]))
    if result == "검수 전" or not sources or any(not ev["location"] for ev, _ in sources):
        return status == "AI 후보·검토 필요"
    if status == "보도에서 언급":
        return all(doc["type"] in {"기사", "발표"} for _, doc in sources)
    return status == "공시에서 확인" and all(
        doc["type"] in FILINGS and ev["original_text"] for ev, doc in sources
    )


def validate(data):
    """구조 오류가 있으면 참조 검사를 생략한다. 반환값은 오류 목록과 끊긴 참조 수."""
    errors = [f"{e.json_path} {e.message}" for e in VALIDATOR.iter_errors(data)]
    if errors:
        return errors, None
    tables = {}
    for name in COLLECTIONS:
        tables[name] = {row["id"]: row for row in data[name]}
        if len(tables[name]) != len(data[name]):
            errors.append(f"{name} ID 중복")

    broken = 0

    def lookup(row, name, key):
        nonlocal broken
        target = tables[name].get(key)
        if target is None:
            errors.append(f"{row['id']} → {name}/{key} 참조 없음")
            broken += 1
        return target

    for event in data["events"]:
        for key in event["source_ids"]:
            lookup(event, "documents", key)

    successors = set()
    for doc in data["documents"]:
        key, published = doc["id"], doc["published_on"]
        if published and published > doc["collected_on"]:
            errors.append(f"{key} 수집일 이후 공개")
        if doc["type"] not in FILINGS:
            if doc["receipt_no"] or doc["company_id"] or doc["corrects_id"]:
                errors.append(f"{key} 비공시 문서의 공시 필드")
            continue
        lookup(doc, "companies", doc["company_id"])
        if not published or key != doc["receipt_no"] or not matches_receipt(doc["url"], key):
            errors.append(f"{key} 공시 공개일·접수번호·URL 오류")
        previous = doc["corrects_id"]
        if previous:
            prior = lookup(doc, "documents", previous)
            if previous in successors:
                errors.append(f"{previous} 정정 분기")
            successors.add(previous)
            if prior and (prior["type"] != doc["type"] or prior["company_id"] != doc["company_id"]
                          or not published or not prior["published_on"]
                          or prior["published_on"] >= published):
                errors.append(f"{key} 정정 대상·순서 오류")

    for ev in data["evidence"]:
        doc = lookup(ev, "documents", ev["document_id"])
        if not doc:
            continue
        if doc["type"] in FILINGS:
            if ev["location_url"] and not matches_receipt(ev["location_url"], doc["id"]):
                errors.append(f"{ev['id']} 문서 위치 접수번호 불일치")
        elif ev["original_text"] is not None:
            errors.append(f"{ev['id']} 공시 외 원문 저장 금지")

    for rel in data["relations"]:
        lookup(rel, "events", rel["from_id"])
        lookup(rel, "companies", rel["to_id"])
        sources = []
        for key in rel["evidence_ids"]:
            ev = lookup(rel, "evidence", key)
            doc = ev and tables["documents"].get(ev["document_id"])
            if doc:
                sources.append((ev, doc))
                if doc["type"] in FILINGS and doc["company_id"] != rel["to_id"]:
                    errors.append(f"{rel['id']} 근거 기업 불일치")
                if (rel["review"]["reviewed_on"] and doc["published_on"]
                        and rel["review"]["reviewed_on"] < doc["published_on"]):
                    errors.append(f"{rel['id']} 공개 전 검수")
        if not status_valid(rel, sources):
            errors.append(f"{rel['id']} 근거 상태와 검수 기록 불일치")

    # 정정본은 해당 보고서의 수치 전체를 담아야 이전 버전을 대체할 수 있다.
    metrics = {key: set() for key in tables["documents"]}
    for row in data["financials"]:
        key = row["id"]
        lookup(row, "companies", row["company_id"])
        doc = lookup(row, "documents", row["document_id"])
        if row["period_start"] > row["period_end"]:
            errors.append(f"{key} 대상 기간 역전")
        if doc:
            if doc["type"] != "사업보고서" or row["company_id"] != doc["company_id"]:
                errors.append(f"{key} 공시 종류·기업 불일치")
            if row["version"] != ("정정" if doc["corrects_id"] else "원본"):
                errors.append(f"{key} 적용 버전 불일치")
            metric = tuple(row[k] for k in ("account", "period_start", "period_end", "statement", "basis"))
            group = metrics[doc["id"]]
            if metric in group:
                errors.append(f"{key} 동일 공시 수치 중복")
            group.add(metric)
        if row["approval_document_id"]:
            approval = lookup(row, "documents", row["approval_document_id"])
            if approval and doc and (
                not row["pending_at_filing"] or approval["type"] != "정기주주총회 결과"
                or approval["company_id"] != row["company_id"] or not approval["published_on"]
                or not doc["published_on"] or approval["published_on"] < doc["published_on"]
            ):
                errors.append(f"{key} 주총 결과 연결 오류")
    for doc in data["documents"]:
        prior = doc["corrects_id"]
        if prior in metrics and not metrics[prior].issubset(metrics[doc["id"]]):
            errors.append(f"{doc['id']} 정정 수치 누락")
    return errors, broken


def check_pilot(data):
    """일반 스키마와 별도로 S1에서 확정한 표본과 공개 경계를 점검한다."""
    errors = []
    counts = {"companies": 3, "events": 1, "documents": 10, "evidence": 3,
              "relations": 3, "financials": 6}
    for key, expected in counts.items():
        if len(data[key]) != expected:
            errors.append(f"{key} 파일럿 수량 불일치")
    if any(r["status"] != "공시에서 확인" for r in data["relations"]):
        errors.append("파일럿 검수 상태 불일치")
    for day, expected in [("2025-03-10", 0), ("2025-03-11", 1), ("2026-03-12", 5), ("2026-03-20", 6)]:
        rows = as_of(day, data)["financials"]
        if len(rows) != expected:
            errors.append(f"{day} 공개 수치 수 불일치")
        for row in rows:
            if row["document_id"] == "20260312001230":
                approval = "20260320800648" if day >= "2026-03-20" else None
                if not row["pending_at_filing"] or row["approval_document_id"] != approval:
                    errors.append(f"{day} 한미반도체 주총 결과 불일치")
    for company in data["companies"]:
        pair = [r for r in data["financials"] if r["company_id"] == company["id"]]
        if len(pair) != 2 or financial_comparability(*pair) != "비교 가능":
            errors.append(f"{company['name']} 연간 비교 실패")
    return errors


def main():
    try:
        data = load_sample()
    except (OSError, ValueError) as exc:
        print(f"샘플 읽기 오류 {exc}")
        return 1
    errors, broken = validate(data)
    if broken is not None:
        print(" ".join(f"{key}={len(data[key])}" for key in COLLECTIONS))
    if not errors:
        errors.extend(check_pilot(data))
    for message in errors:
        print(message)
    refs = "검사 생략" if broken is None else f"{broken}건"
    print(f"오류 {len(errors)}건, 끊긴 참조 {refs}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
