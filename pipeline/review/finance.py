"""S2의 검증을 통과한 JSON을 위한 날짜·재무 규칙."""

import json
from calendar import monthrange
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


def load_sample():
    return json.loads((DATA / "sample/blackwell.json").read_text(encoding="utf-8"))


def as_of(cutoff, data=None):
    """공개일 당일까지의 문서 이력과 각 보고서의 유효 수치를 반환한다."""
    if data is None:
        data = load_sample()
    if isinstance(cutoff, str):
        cutoff = date.fromisoformat(cutoff)
    docs = {
        doc["id"]: doc for doc in data["documents"]
        if doc["published_on"] and date.fromisoformat(doc["published_on"]) <= cutoff
    }
    # 각 정정 문서는 직전 버전을 대체한다. 문서 이력 자체는 남긴다.
    replaced = {doc["corrects_id"] for doc in docs.values()}
    values = []
    for row in data["financials"]:
        if row["document_id"] not in docs or row["document_id"] in replaced:
            continue
        visible = row.copy()
        if row["approval_document_id"] not in docs:
            visible["approval_document_id"] = None
        values.append(visible)
    return {"documents": list(docs.values()), "financials": values}


def period_length(row):
    start = date.fromisoformat(row["period_start"])
    end = date.fromisoformat(row["period_end"])
    if start > end:
        raise ValueError("대상 기간 역전")
    # 윤년과 평년의 연간 실적, 일수가 다른 온전한 분기는 달력 월로 비교한다.
    if start.day == 1 and end.day == monthrange(end.year, end.month)[1]:
        return ("months", (end.year - start.year) * 12 + end.month - start.month + 1)
    return ("days", (end - start).days + 1)


def financial_comparability(left, right):
    if any(row is None or row.get("amount") is None for row in (left, right)):
        return "미공개"
    fields = ("company_id", "account", "statement", "basis", "unit", "currency")
    if any(left[key] != right[key] for key in fields) or period_length(left) != period_length(right):
        return "비교 불가"
    return "비교 가능"
