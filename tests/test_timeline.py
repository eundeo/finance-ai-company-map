"""S4. 외부 요청 없이 실제 Chrome / Chromium에서 S2 판정과 공시 대조표를 확인한다."""
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

from pipeline.review.finance import as_of, financial_comparability, load_sample

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/dev/S4-타임라인/evidence"


def capture(page, name):
    if os.getenv("S4_CAPTURE") == "1":
        page.locator("#cutoff").blur()
        page.mouse.move(0, 0)
        page.screenshot(path=EVIDENCE / (name + ".png"), full_page=True)


def open_company(page, url, index=0):
    page.goto(url)
    page.locator(".company").nth(index).click()
    page.click("#timelineLink")
    expect(page.locator("#company")).to_have_text(load_sample()["companies"][index]["name"])


def verify_snapshot(page, day, data, company):
    page.fill("#cutoff", day)
    expect(page.locator("#snapshot")).to_contain_text(day)
    expected = as_of(day, data)
    result = page.evaluate("""async ([day, data]) =>
        (await import('./finance.js')).asOf(day, data)""", [day, data])
    assert result == expected
    docs = {d["id"]: d for d in expected["documents"] if d["company_id"] == company}
    rows = [r for r in expected["financials"] if r["company_id"] == company]
    expect(page.locator("#history time")).to_have_text(
        ["2024-03-18"] + sorted(d["published_on"] for d in docs.values()))
    expect(page.locator("tbody strong")).to_have_text([f'{r["amount"]:,}' for r in rows])
    assert page.locator("tbody a").evaluate_all("links => links.map(a => a.href)") == [
        docs[key]["url"] for row in rows for key in (row["document_id"], row["approval_document_id"]) if key
    ]
    for row in data["financials"]:
        if row["company_id"] == company and row["document_id"] not in [r["document_id"] for r in rows]:
            assert f'{row["amount"]:,}' not in page.locator("body").inner_text()
    if len(rows) < 2:
        expect(page.locator("#growth strong")).to_have_text("미공개")


@pytest.mark.parametrize("index", range(3))
def test_timeline_hides_future_disclosures(page, url, index):
    data = load_sample()
    company = data["companies"][index]["id"]
    open_company(page, url, index)
    expect(page.locator("#collected")).to_have_text("데이터 수집일 2026-12-19")
    for day in ("2024-03-19", "2025-03-10", "2025-03-11", "2026-03-09", "2026-03-10",
                "2026-03-11", "2026-03-12", "2026-03-16", "2026-03-17", "2026-03-19", "2026-03-20"):
        verify_snapshot(page, day, data, company)
        if index == 2:
            pending = day >= "2026-03-12"
            expect(page.locator("mark")).to_have_count(int(pending))
            if pending:
                expect(page.locator("mark")).to_have_text("공시 당시 주총 승인 전")
            expect(page.get_by_text("주총 결과 ·", exact=False)).to_have_count(int(day >= "2026-03-20"))
            if day in ("2024-03-19", "2026-03-11", "2026-03-12", "2026-03-20"):
                capture(page, "hanmi-" + day)
        elif day == "2026-03-17":
            capture(page, "timeline-" + company)


def test_timeline_hides_future_disclosures_correction(page, url):
    # S2의 가상 전면 정정. 배포 샘플과 시연 화면에는 사용하지 않는다.
    data = load_sample()
    old = data["financials"][0]
    doc = next(d for d in data["documents"] if d["id"] == old["document_id"])
    key = "20250401000000"
    data["documents"].insert(0, dict(doc, id=key, receipt_no=key, corrects_id=doc["id"],
                                     published_on="2025-04-01", url=doc["url"].replace(doc["id"], key)))
    data["financials"].insert(0, dict(old, id="가상-정정", document_id=key,
                                      amount=old["amount"] + 1, version="정정"))
    page.route("**/blackwell.json", lambda route: route.fulfill(json=data))
    open_company(page, url)
    for day in ("2025-03-31", "2025-04-01", "2025-04-02", "2025-03-31"):
        verify_snapshot(page, day, data, old["company_id"])
        expect(page.locator("tbody a")).to_contain_text("원본" if day < "2025-04-01" else "정정")


def test_rule_parity(page, url):
    left, right = load_sample()["financials"][:2]
    pairs = [(left, right), (None, right)]
    for field, value in [("company_id", "00000001"), ("account", "영업이익"), ("currency", "USD"),
                         ("statement", "별도"), ("basis", "당기"), ("unit", "원"),
                         ("amount", None), ("amount", 0), ("period_end", "2025-03-31")]:
        pairs.append((left, dict(right, **{field: value})))
    # 월 전체, 일수 동일/상이, 일수와 개월 수의 숫자만 같은 경우
    pairs.extend([
        (dict(left, period_end="2024-02-29"), dict(right, period_end="2025-02-28")),
        (dict(left, period_end="2024-01-12"), dict(right, period_end="2025-01-12")),
        (dict(left, period_end="2024-01-12"), dict(right, period_end="2025-01-13")),
        (dict(left, period_end="2024-01-12"), right),
    ])
    page.goto(url + "timeline/")
    actual = page.evaluate("""async pairs => {
        const {financialComparability} = await import('./finance.js');
        return pairs.map(pair => financialComparability(...pair));
    }""", pairs)
    assert actual == [financial_comparability(*pair) for pair in pairs]


@pytest.mark.parametrize("change", [
    {"statement": "별도"}, {"basis": "당기"}, {"unit": "원"}, {"currency": "USD"},
    {"period_end": "2025-03-31"}, {"account": "영업이익"}, {"amount": None}, None,
])
def test_timeline_incomparable_and_missing(page, url, change):
    data = load_sample()
    if change is None:
        data["financials"].pop(1)
    else:
        data["financials"][1].update(change)
    page.route("**/blackwell.json", lambda route: route.fulfill(json=data))
    open_company(page, url)
    status = "미공개" if change in (None, {"amount": None}) else "비교 불가"
    expect(page.locator("#growth strong")).to_have_text(status)
    assert "%" not in page.locator("#growth").inner_text()
    if status == "미공개":
        expect(page.locator("tbody tr").last).to_contain_text(status)
    if change == {"statement": "별도"}:
        page.locator("header span").evaluate(
            "el => el.textContent = '화면 테스트용 가상 사례 · FY2025 별도 가정 · 실제 공시와 다름'")
        capture(page, "incomparable-test")


@pytest.mark.parametrize("index", range(3))
def test_growth_rate_matches_source(page, url, index):
    # S1 원 공시 대조표를 독립적으로 읽어 금액과 접수번호, 공개일을 검증한다.
    pilot = (ROOT / "docs/pilot.md").read_text(encoding="utf-8")
    name = load_sample()["companies"][index]["name"]
    entries = [line.strip("|").split(" | ") for line in pilot.splitlines()
               if line.startswith("| " + name + " | 202") and " | 연결 | " in line]
    assert len(entries) == 2
    open_company(page, url, index)
    amounts = []
    for i, entry in enumerate(entries):
        period, amount, filing = entry[1], entry[3], entry[4]
        href = filing.split("](")[1].split(")")[0]
        day = filing.split(" · ")[1]
        row = page.locator("tbody tr").nth(i)
        expect(row.locator("strong")).to_have_text(amount)
        expect(row.locator("a").first).to_have_attribute("href", href)
        expect(row.locator("a").first).to_contain_text("원본")
        for field in (period.replace("~", " ~ "), "매출액", "백만원 (KRW)", "연결 · 누적", day):
            expect(row).to_contain_text(field)
        expect(page.locator("#growth small")).to_contain_text(period.replace("~", " ~ "))
        if os.getenv("S4_DART") == "1":
            with page.expect_popup() as opened:
                row.locator("a").first.click()
            tab = opened.value
            try:
                expect(tab).to_have_url(href)
                tab.get_by_text("요약재무정보", exact=False).first.click(timeout=15000)
                line = tab.frame_locator("iframe#ifrm").locator("tr").filter(has_text=amount).first
                cells = line.inner_text(timeout=15000).split()
                assert cells[:2] == ["매출액", amount]
            finally:
                tab.close()
        amounts.append(int(amount.replace(",", "")))
    a, b = amounts
    expect(page.locator("#growth strong")).to_have_text(f"{(b-a)/a:+.2%}")
    expect(page.locator("#growth p")).to_have_text(f"({b:,} − {a:,}) ÷ {a:,} × 100")


def test_zero_denominator(page, url):
    data = load_sample()
    data["financials"][0]["amount"] = 0
    page.route("**/blackwell.json", lambda route: route.fulfill(json=data))
    open_company(page, url)
    expect(page.locator("tbody strong").first).to_have_text("0")
    expect(page.locator("#growth strong")).to_have_text("비교 불가")
    expect(page.locator("#growth p")).to_contain_text("기준 금액이 0")


def test_mobile_navigation_and_cutoff(page, url):
    page.set_viewport_size({"width": 390, "height": 844})
    open_company(page, url)
    page.click('[data-day="2026-03-11"]')
    for index, company in enumerate(load_sample()["companies"]):
        page.locator("nav a").nth(index).click()
        expect(page.locator("#company")).to_have_text(company["name"])
        expect(page.locator("#cutoff")).to_have_value("2026-03-11")
        expect(page.locator("tbody strong")).to_have_count(2 if index == 1 else 1)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click('[data-day="2026-03-20"]')
    page.reload()
    expect(page.locator("mark")).to_be_visible()
    assert page.evaluate("""[document.documentElement, ...document.querySelectorAll('table, tr, #history')]
        .every(e => e.scrollWidth <= e.clientWidth)""")
    capture(page, "mobile-hanmi")
    page.fill("#cutoff", "")
    expect(page.locator("#notice")).to_contain_text("기준일")
    expect(page.locator("tbody a")).to_have_count(0)
    expect(page.locator("tbody strong")).to_have_count(0)
    page.click("#back")
    expect(page.locator("#panelTitle")).to_have_text("한미반도체")
