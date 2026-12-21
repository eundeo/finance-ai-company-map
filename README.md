# 뉴스·공시 기업 탐색 지도

주식 입문자와 대학생이 **뉴스와 기업이 어떤 사업으로 연결되는지** 공시에서 확인하는 정적 웹 데모입니다. NVIDIA Blackwell 발표에서 출발해 국내 세 기업의 HBM(고대역폭 메모리) 관련 사업을 조사하고, 조회일에 공개된 연간 연결 매출액을 비교합니다.

[발표자료 PDF](docs/submission/금융인공지능실무_기말_뉴스공시기업탐색지도_v1.pdf) · [편집용 PPTX](docs/submission/금융인공지능실무_기말_뉴스공시기업탐색지도_v1.pptx) · [결과 보고서](docs/dev/S8-제출/report.md) · [제출 요건](docs/submission.md)

![Blackwell 공개와 국내 세 기업의 HBM 사업 관계 지도. S3 map.png, a873236](docs/dev/S3-지도/evidence/map.png)

## 로컬 시연

Python 3.9 이상이 필요합니다. 저장소를 내려받아 루트에서 다음 명령을 실행하고 Chrome으로 [기업 탐색 지도](http://127.0.0.1:8000/web/)를 여세요. 종료는 Ctrl+C입니다.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

1. Blackwell 공개(2024-03-18)를 선택한 지도에서 한미반도체 연결선을 누릅니다. 기업 이름을 누르면 기업 정보도 펼칩니다. 폭 660px 이하에서는 목록을 사용합니다.
2. [근거 패널](docs/dev/S3-지도/evidence/map-00161383.png)의 **해당 절 열기**에서 사업보고서 II.1의 HBM 열압착 본더 문구를 찾습니다. 이 근거로 특정 제품 납품이나 매출 변동 원인을 판단할 수 없습니다.
3. **재무 타임라인 보기**에서 [2026-03-11](docs/dev/S4-타임라인/evidence/hanmi-2026-03-11.png)과 [03-12](docs/dev/S4-타임라인/evidence/hanmi-2026-03-12.png)를 비교합니다. FY2025 매출액은 공시일인 12일부터 보이고 [03-20](docs/dev/S4-타임라인/evidence/hanmi-2026-03-20.png)부터 주총 결과 링크도 나타납니다. 기업을 바꿔도 기준일을 유지합니다.

Tab과 Enter로 선택하고 Esc로 닫을 수 있습니다. 주소의 `#event=blackwell&view=map&relation=business-00164779`처럼 선택 상태를 공유할 수 있습니다. 샘플과 [d3-hierarchy 3.1.2](web/vendor/d3-hierarchy.min.js)([ISC](web/vendor/d3-hierarchy.LICENSE))를 포함하므로 시연에 인증키나 네트워크가 필요 없습니다. 원문 열람과 테스트 의존성 설치에는 인터넷이 필요합니다. 파일을 직접 열면 JSON을 읽지 못할 수 있습니다.

## 설치와 검증

macOS 또는 Linux에서 Python, venv, pip와 Chrome을 준비합니다. 저장소 루트의 새 터미널에서 실행합니다. 테스트는 자체 임시 서버를 엽니다.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pipeline.review.validate
S3_BROWSER=chrome python -m pytest -q
```

Chrome이 없다면 `python -m playwright install chromium` 후 `python -m pytest -q`로 실행할 수 있습니다. [추가 검증 방법](tests/README.md)에는 외부 DART 대조 절차도 있습니다. 확인 환경은 Python 3.9.6, pytest 8.4.2, jsonschema 4.25.1, Playwright 1.51.0, Chrome 159.0.8154.108입니다.

## 데이터와 구현 설계

[검수 샘플](data/sample/blackwell.json)의 수집일과 최초 재무 조회 기준일은 **2026-12-19**입니다. [파일럿 기록](docs/pilot.md)에 이벤트 1건, SK하이닉스·삼성전자·한미반도체의 사업 근거와 FY2024·FY2025 연결 매출액(각 12개월 누적, 백만원 KRW)을 정리했습니다. 사용자 위임을 받은 개발팀장(AI 봇)이 S1에서 DART 원문을 내려받아 대조했습니다.

```mermaid
flowchart TD
  A["NVIDIA 발표와 사양, 보도 메타데이터, DART 공시"] --> B["원문 대조 기록 docs/pilot.md"]
  B --> C["검수 샘플 data/sample/blackwell.json"]
  C --> D["Python 검증 pipeline/review"]
  C --> E["web/app.js 관계 지도와 목록"]
  E --> F["web/evidence/panel.js 근거 패널"]
  F --> G["web/timeline/timeline.js 재무 타임라인"]
  C --> G
  G --> H["web/timeline/finance.js 공개일 필터와 비교 판정"]
  F --> I["DART 원문과 해당 절"]
  G --> I
```

[검증기](pipeline/review/validate.py)는 별도로 실행합니다. [웹 화면](web/README.md)은 동일한 JSON을 직접 읽습니다. 재무 기준일은 타임라인에만 적용하고 근거 패널은 수집일까지 검수한 자료를 보여 줍니다.

## 평가 결과와 한계

| 항목 | 확인 결과 | 근거 |
|---|---|---|
| 데이터 무결성 | 오류 0건, 끊긴 참조 0건 | [S2 검증](docs/dev/S2-데이터/report.md) |
| 기업 연결 근거 | 세 관계 모두 ‘공시에서 확인’. Reuters 게재본은 HTTP 403으로 확인 필요 | [S3 대조](docs/dev/S3-지도/report.md) |
| 재무 표시 | 매출액 6건과 전년 대비 증감률 3건 대조. 정정은 테스트용 가상 사례로만 검증 | [S4 대조](docs/dev/S4-타임라인/report.md) |
| 첫 사용자 관찰(S4 M7) | 시연 연기, 미측정 | [관찰 양식](docs/dev/S4-타임라인/observation.md) |
| 수집 자동화(S5), 규칙·AI 추출(S6), 정확성·사용자 평가(S7) | 미구현·미측정. 정확도나 탐색 시간 개선을 판단할 수 없음 | [단계별 범위](docs/dev/README.md) |

Chrome 외 브라우저와 실물 휴대전화는 검증하지 않았습니다. 수집일 이후 공시는 자동 반영하지 않으며 같은 날 여러 정정과 일부 계정 정정은 지원하지 않습니다. 이 사례는 공시 탐색 학습용입니다.
