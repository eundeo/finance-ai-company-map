"""S2 검수 샘플 회귀 검사. 변형 사례는 매번 메모리에서만 만든다."""

from datetime import date

import pytest
from jsonschema import Draft202012Validator

from pipeline.review.schema_docs import render
from pipeline.review.finance import DATA, as_of, financial_comparability, load_sample
from pipeline.review.validate import SCHEMA, check_pilot, validate


@pytest.fixture
def sample():
    return load_sample()


def test_pilot(sample):
    Draft202012Validator.check_schema(SCHEMA)
    assert validate(sample) == ([], 0)
    assert len(sample["events"]) == 1
    event, = sample["events"]
    assert event["occurred_on"] == "2024-03-18" and "Blackwell" in event["title"]
    assert set(event["source_ids"]) == {"nvidia-announcement", "reuters", "gb200"}
    assert len(sample["documents"]) == 10
    assert all(d["corrects_id"] is None for d in sample["documents"])
    assert {c["id"]: c["name"] for c in sample["companies"]} == {
        "00164779": "SK하이닉스", "00126380": "삼성전자", "00161383": "한미반도체"
    }
    assert len(sample["evidence"]) == len(sample["relations"]) == 3
    assert {r["to_id"] for r in sample["relations"]} == {c["id"] for c in sample["companies"]}
    for rel in sample["relations"]:
        assert rel["status"] == "공시에서 확인" and rel["type"] == "사업 영위"
        assert rel["review"] == {
            "result": "확인", "reviewer": "개발팀장(사용자 위임)", "reviewed_on": "2026-12-19"
        }
    assert all(e["location_url"] and "HBM" in e["original_text"] for e in sample["evidence"])
    assert len(sample["financials"]) == 6
    documents = {d["id"]: d for d in sample["documents"]}
    assert {
        r["document_id"]: (r["company_id"], r["amount"], documents[r["document_id"]]["published_on"])
        for r in sample["financials"]
    } == {
        "20250319000665": ("00164779", 66192960, "2025-03-19"),
        "20260317000635": ("00164779", 97146675, "2026-03-17"),
        "20250311001085": ("00126380", 300870903, "2025-03-11"),
        "20260310002820": ("00126380", 333605938, "2026-03-10"),
        "20250313001171": ("00161383", 558917, "2025-03-13"),
        "20260312001230": ("00161383", 576685, "2026-03-12"),
    }
    for row in sample["financials"]:
        year = int(row["document_id"][:4]) - 1
        assert (row["period_start"], row["period_end"]) == (f"{year}-01-01", f"{year}-12-31")
        assert (row["account"], row["statement"], row["basis"], row["currency"], row["unit"]) == (
            "매출액", "연결", "누적", "KRW", "백만원"
        )


def test_company_identity(sample):
    # 가상 동명 기업도 고유번호가 다르면 별개다.
    company = sample["companies"][0]
    sample["companies"].append(dict(company, id="00000001"))
    assert validate(sample) == ([], 0)
    sample["relations"][0]["to_id"] = "00000001"
    sample["financials"][0]["company_id"] = "00000001"
    errors, broken = validate(sample)
    assert broken == 0 and len(errors) == 2
    assert all("기업 불일치" in e for e in errors)


def test_evidence_status_rules(sample):
    rel, ev = sample["relations"][0], sample["evidence"][0]
    assert validate(sample) == ([], 0)
    ev["location"] = None
    assert validate(sample)[0]
    rel["status"] = "AI 후보·검토 필요"
    assert validate(sample) == ([], 0)
    ev["location"] = "가상 위치"
    rel["review"] = {"result": "검수 전", "reviewer": None, "reviewed_on": None}
    assert validate(sample) == ([], 0)
    rel["status"] = "공시에서 확인"
    assert validate(sample)[0]
    rel["review"] = dict(sample["relations"][1]["review"])
    rel["status"] = "보도에서 언급"
    assert validate(sample)[0]
    ev.update(document_id="reuters", original_text=None, location_url=None)
    assert validate(sample) == ([], 0)
    rel["status"] = "공시에서 확인"
    assert validate(sample)[0]
    rel["review"]["result"] = "확인 불가"
    rel.update(status="공개 자료로 확인 불가", evidence_ids=[])
    assert validate(sample)[0]
    rel["open_question"] = "관련 사업을 확인할 공개 문서가 있는가?"
    assert validate(sample) == ([], 0)
    rel["evidence_ids"] = [ev["id"]]
    assert validate(sample)[0]


def test_as_of(sample):
    assert as_of("2024-03-17") == {"documents": [], "financials": []}
    assert not as_of("2025-03-10")["financials"]
    first, = as_of(date(2025, 3, 11))["financials"]
    assert first["document_id"] == "20250311001085"
    assert len(as_of("2026-03-11")["financials"]) == 4
    for day, approval in [("2026-03-12", None), ("2026-03-19", None), ("2026-03-20", "20260320800648")]:
        snap = as_of(day, sample)
        assert all(d["published_on"] and d["published_on"] <= day for d in snap["documents"])
        assert any(d["id"] == "20260320800648" for d in snap["documents"]) == bool(approval)
        hanmi, = [r for r in snap["financials"] if r["document_id"] == "20260312001230"]
        assert hanmi["pending_at_filing"] and hanmi["amount"] == 576685
        assert hanmi["approval_document_id"] == approval


def test_as_of_virtual_correction(sample):
    """가상 정정. 실제 접수나 실제 변경액이 아니며 JSON에 저장하지 않는다."""
    old = sample["financials"][0]
    original = next(d for d in sample["documents"] if d["id"] == old["document_id"])
    key = "20250401000000"
    corrected = dict(original, id=key, receipt_no=key, corrects_id=original["id"],
                     published_on="2025-04-01", url=original["url"].replace(original["id"], key))
    sample["documents"].insert(0, corrected)
    new = dict(old, id="가상-정정", amount=old["amount"] + 1, document_id=key, version="정정")
    sample["financials"].insert(0, new)
    assert validate(sample) == ([], 0)
    for day, expected in [("2025-03-31", old), ("2025-04-01", new), ("2025-04-02", new)]:
        snap = as_of(day, sample)
        assert (corrected in snap["documents"]) == (expected == new)
        assert original in snap["documents"]
        assert [r for r in snap["financials"] if r["company_id"] == old["company_id"]] == [expected]
    corrected["corrects_id"] = key
    assert validate(sample)[0]


def test_financial_comparability(sample):
    for company in sample["companies"]:
        left, right = [r for r in sample["financials"] if r["company_id"] == company["id"]]
        assert financial_comparability(left, right) == "비교 가능"
    for field, value in [
        ("unit", "원"), ("currency", "USD"), ("statement", "별도"), ("basis", "당기"),
        ("period_end", "2025-03-31"), ("account", "영업이익"), ("company_id", "00000001"),
    ]:
        assert financial_comparability(left, dict(right, **{field: value})) == "비교 불가"
    assert financial_comparability(left, dict(right, amount=0)) == "비교 가능"
    assert financial_comparability(left, dict(right, amount=None)) == "미공개"
    assert financial_comparability(None, right) == "미공개"


@pytest.mark.parametrize("table,field,value", [
    ("events", "source_ids", ["missing"]), ("relations", "evidence_ids", ["missing"]),
    ("evidence", "document_id", "missing"), ("financials", "document_id", "missing"),
    ("financials", "approval_document_id", "missing"),
])
def test_broken_reference(sample, table, field, value):
    sample[table][0][field] = value
    errors, broken = validate(sample)
    assert errors and broken == 1


@pytest.mark.parametrize("table,field,value", [
    ("documents", "published_on", "2024-02-30"), ("documents", "body", "가상 본문"),
    ("evidence", "document_id", "reuters"), ("evidence", "location", " "),
    ("evidence", "location_url", "https://dart.fss.or.kr/report/viewer.do?rcpNo=0"),
    ("companies", "id", "00126380"), ("financials", "version", "정정"),
    ("financials", "approval_document_id", "20260320800648"),
])
def test_reject_invalid_data(sample, table, field, value):
    sample[table][0][field] = value
    assert validate(sample)[0]


def test_schema_documentation():
    assert (DATA / "schema.md").read_text(encoding="utf-8") == render()


def test_pilot_sources(sample):
    pilot = (DATA.parent / "docs/pilot.md").read_text(encoding="utf-8")
    for doc in sample["documents"]:
        assert doc["url"] in pilot
    for ev in sample["evidence"]:
        assert ev["location_url"] in pilot
        assert ev["original_text"] in pilot
    assert all(row["location"] in pilot for row in sample["financials"])


def test_pilot_constraints(sample):
    assert not check_pilot(sample)
    sample["financials"][0]["unit"] = "원"
    sample["financials"][-1]["approval_document_id"] = None
    assert validate(sample) == ([], 0)
    errors = check_pilot(sample)
    assert any("연간 비교 실패" in e for e in errors)
    assert any("주총 결과 불일치" in e for e in errors)
