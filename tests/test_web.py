"""S3 화면 검증. 외부 출처 접속 없이 샘플과 브라우저의 결과를 대조한다."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data/sample/blackwell.json"
SCOPE = "특정 NVIDIA 제품 납품 여부와 매출 변동 원인은 확인 범위 밖"


@pytest.fixture(scope="module")
def url():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}/web/"
        server.shutdown()
        thread.join()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        channel = os.getenv("S3_BROWSER")
        if not channel and not Path(pw.chromium.executable_path).exists():
            channel = "chrome"
        instance = pw.chromium.launch(channel=channel)
        yield instance
        instance.close()


@pytest.fixture
def page(browser):
    tab = browser.new_page(viewport={"width": 1366, "height": 920}, reduced_motion="reduce")
    tab.set_default_timeout(4000)
    yield tab
    tab.close()


def capture(page, name):
    if os.getenv("S3_CAPTURE") == "1":
        dest = ROOT / "docs/dev/S3-지도/evidence" / (name + ".png")
        page.screenshot(path=dest, full_page=True)


def sample():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


def test_edge_opens_correct_evidence(page, url):
    data = sample()
    page.goto(url)
    page.select_option("#event", "blackwell")
    expect(page.locator(".edge")).to_have_count(3)
    expect(page.locator(".company .name")).to_have_text([c["name"] for c in data["companies"]])
    expect(page.locator(".source a")).to_have_count(3)
    for index, doc in enumerate(data["documents"][:3]):
        expect(page.locator(".source a").nth(index)).to_have_attribute("href", doc["url"])
    expect(page.locator("#panel")).to_contain_text("링크 확인 필요")
    expect(page.locator("#panel")).to_contain_text("공개일 미확인")
    capture(page, "map")
    for mode in ("map", "list", "mobile"):
        if mode == "list":
            page.click("#list")
        if mode == "mobile":
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(url)
            expect(page.locator("nav")).to_be_hidden()
        for relation in data["relations"]:
            company = next(c for c in data["companies"] if c["id"] == relation["to_id"])
            evidence = next(e for e in data["evidence"] if e["id"] == relation["evidence_ids"][0])
            doc = next(d for d in data["documents"] if d["id"] == evidence["document_id"])
            selector = f'[data-id="{relation["id"]}"]'
            page.click(".edge" + selector + " text" if mode == "map" else "li " + selector)
            expect(page.locator("#panelTitle")).to_have_text(company["name"])
            expect(page.locator("#reason")).to_have_text(relation["description"])
            expect(page.locator("#status")).to_have_text(relation["status"])
            expect(page.locator("[data-evidence]")).to_have_attribute("data-evidence", evidence["id"])
            expect(page.locator("blockquote")).to_have_text(evidence["original_text"])
            expect(page.locator("#citations p")).to_have_text(evidence["location"])
            expect(page.locator("#citations small")).to_contain_text(doc["published_on"])
            expect(page.locator(".links a").first).to_have_attribute("href", evidence["location_url"])
            expect(page.locator(".links a").last).to_have_attribute("href", doc["url"])
            expect(page.locator(".caution p")).to_have_text(SCOPE)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            capture(page, mode + "-" + company["id"])


def test_status_label_and_line_style(page, url):
    data = sample()
    labels = ["공시에서 확인", "보도에서 언급", "AI 후보·검토 필요", "공개 자료로 확인 불가"]
    # 화면 표시만 검증하는 가상 네 행. 파일에 쓰거나 실제 검수 자료로 표시하지 않는다.
    data["relations"].append(dict(data["relations"][0], id="test", to_id="00000004"))
    data["companies"].append(dict(data["companies"][0], id="00000004"))
    for i, (relation, company) in enumerate(zip(data["relations"], data["companies"])):
        company["name"] = f"테스트 기업 {i + 1}"
        relation.update(status=labels[i], evidence_ids=[])
    data["relations"][0]["evidence_ids"] = ["hbm-00164779"]
    page.route("**/blackwell.json", lambda route: route.fulfill(json=data))
    page.goto(url)
    expect(page.locator(".company text:last-child")).to_have_text(labels)
    wires = page.locator(".wire").evaluate_all(
        "els => els.map(el => [getComputedStyle(el).strokeDasharray, getComputedStyle(el).opacity])"
    )
    assert wires == [["none", "1"], ["4px, 2px", "1"], ["0.1px, 3px", "1"], ["none", "0.38"]]
    page.add_style_tag(content="body { filter: grayscale(1) }")
    capture(page, "status-grayscale")
    page.click("#list")
    expect(page.locator("li .status")).to_have_text(labels)
    for i, style in enumerate(["solid", "dashed", "dotted", "solid"]):
        page.locator("li a").nth(i).click()
        expect(page.locator("#status")).to_have_text(labels[i])
        for label in (page.locator("li .status").nth(i), page.locator("#status .status")):
            assert label.evaluate("""el => {
                const css = getComputedStyle(el, '::before')
                return [css.borderTopStyle, css.opacity]
            }""") == [style, "0.38" if i == 3 else "1"]


def test_navigation_and_keyboard(page, url):
    page.goto(url)
    for _ in range(4):
        page.keyboard.press("Tab")
    edge = page.locator(".edge").first
    expect(edge).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#panel")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#close")).to_be_focused()
    for _ in range(2):
        page.keyboard.press("Tab")
    expect(page.locator(".links a").first).to_be_focused()
    page.keyboard.press("Escape")
    expect(edge).to_be_focused()
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.locator("#companyInfo")).to_be_visible()
    expect(page.locator("#companyInfo")).to_contain_text("종목코드 미확인 · 사명 이력 미확인")
    page.click("#list")
    page.reload()
    expect(page.locator("#panelTitle")).to_have_text("SK하이닉스")
    expect(page.locator("li a").first).to_have_attribute("aria-current", "true")
    page.locator("li a").nth(1).press("Enter")
    expect(page.locator("#panelTitle")).to_have_text("삼성전자")
    page.go_back()
    expect(page.locator("#panelTitle")).to_have_text("SK하이닉스")
    page.go_forward()
    expect(page.locator("#panelTitle")).to_have_text("삼성전자")
    page.goto(url + "#event=missing&view=X&relation=business-00164779")
    expect(page.locator("#notice")).to_contain_text("선택 주소")
    expect(page.locator(".links")).to_have_count(0)
    page.goto(url + "#event=blackwell&view=map&relation=bad")
    expect(page.locator(".links")).to_have_count(0)
    # 실제 곡선의 클릭 영역도 레이블과 같은 근거를 연다.
    hit = page.locator(".hit").first
    point = hit.evaluate("""el => {
        const p = el.getPointAtLength(el.getTotalLength() * 0.35).matrixTransform(el.getScreenCTM())
        return [p.x, p.y]
    }""")
    page.mouse.click(*point)
    expect(page.locator("#panelTitle")).to_have_text("SK하이닉스")


@pytest.mark.parametrize("failure", ["404", "json", "reference", "library"])
def test_failure(page, url, failure):
    if failure == "library":
        page.route("**/d3-hierarchy.min.js", lambda route: route.abort())
        page.goto(url)
        page.locator("li a").first.click()
        expect(page.locator(".links a")).to_have_count(2)
        return
    data = sample()
    data["relations"][0]["evidence_ids"] = ["missing"]
    response = {"404": {"status": 404}, "json": {"body": "{"}, "reference": {"json": data}}
    page.route("**/blackwell.json", lambda route: route.fulfill(**response[failure]))
    page.goto(url)
    expect(page.locator("#notice")).to_contain_text("불러올 수 없습니다")
    expect(page.locator("#app")).to_be_hidden()


def test_no_causal_claims(page, url):
    page.goto(url)
    expect(page.locator(".source")).to_have_count(3)

    def check():
        text = page.locator("body").inner_text()
        if page.locator(".caution").count():
            expect(page.locator(".caution p")).to_have_text(SCOPE)
            text = text.replace(SCOPE, "", 1)
        for phrase in ("공급", "납품 확정", "수혜", "원인", "실적 증가 원인", "매출 증가", "납품 계약"):
            assert phrase not in text

    check()
    for mode in ("map", "list", "mobile"):
        if mode == "mobile":
            page.set_viewport_size({"width": 390, "height": 844})
        else:
            page.click("#" + mode)
        for i in range(3):
            page.locator(".company").nth(i).click()
            expect(page.locator("#panelTitle")).to_have_text(sample()["companies"][i]["name"])
            if not page.locator("#companyInfo").is_visible():
                page.click("summary")
            check()
