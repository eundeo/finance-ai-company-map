# 뉴스·공시 기업 탐색 지도

금융인공지능 실무 개인 프로젝트입니다. 경제 뉴스를 계기로 기업을 조사하는 주식 입문자와 대학생이 기업의 연결 이유를 공시 원문에서 확인하고, 비교 가능한 재무 수치를 공개 시점과 함께 살펴보는 웹 서비스를 기획합니다.

## 관계 지도와 재무 타임라인 실행

저장소 루트에서 아래 명령을 실행하고 [기업 탐색 지도](http://127.0.0.1:8000/web/)를 엽니다. 종료는 Ctrl+C입니다.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

- Blackwell 공개 이벤트가 선택된 상태로 시작합니다. 연결선은 근거 패널을 열고, 기업 노드는 기업 정보도 펼칩니다. 목록에서도 같은 근거와 원문을 열 수 있습니다. 660px 이하에서는 목록을 사용합니다.
- 근거 패널의 **재무 타임라인 보기**에서 기준일을 바꿉니다. 2026년 3월 11일과 12일의 한미반도체 FY2025 매출액을 비교해 보세요. 20일에는 주총 결과도 열립니다. 기업을 전환해도 기준일을 유지합니다. [S4 개발보고서와 캡처](docs/dev/S4-타임라인/report.md)에 검증 결과와 한계를 기록했습니다.
- 지도에서 Tab과 Enter로 선택하고 Esc로 근거를 닫습니다. 주소의 `#event=blackwell&view=map&relation=business-00164779` 부분에 선택이 저장됩니다. 다른 컴퓨터에서는 그곳에서 실행한 서버 주소에 붙입니다.
- 검수 샘플과 [d3-hierarchy 3.1.2](web/vendor/d3-hierarchy.min.js) ([ISC](web/vendor/d3-hierarchy.LICENSE))는 저장소에 들어 있어 인터넷 없이 시연할 수 있습니다. 출처 원문을 열 때는 인터넷이 필요합니다. 파일을 직접 열면 JSON을 읽지 못할 수 있습니다.
- [S3 개발보고서와 캡처](docs/dev/S3-지도/report.md)에 세 기업의 원문 대조 결과와 링크 제한을 기록했습니다. HBM 사업 관련성만 확인하며 투자 판단용이 아닙니다.

## 검수 샘플과 테스트

Python 3.9 이상과 venv, pip가 필요합니다. 저장소 루트에서 다음 명령으로 가상환경을 만들고 테스트를 실행합니다(macOS·Linux).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium  # Chrome이 설치돼 있으면 생략 가능
python -m pipeline.review.validate
python -m pytest -q
```

검증기는 [Blackwell 샘플](data/sample/blackwell.json)의 오류와 끊긴 참조 수를 출력합니다. [S2 개발보고서](docs/dev/S2-데이터/report.md)에 데이터 규칙과 테스트 결과가 있습니다. 샘플 검증에는 OpenDART 인증키가 필요하지 않습니다. 실제 키는 커밋하지 마세요.

[제출 요건](docs/submission.md)과 [단계별 명세](docs/dev/README.md)에 따라 이번 제출은 S0 → S1 → S2 → S3 → S4 → S8로 진행합니다. 수집 자동화, 규칙·AI 추출, 평가는 제외합니다.

## 첫 데모 범위

이벤트 선택 → 기업 후보 탐색 → 근거 문장 열기 → 재무 수치 확인 → 확인된 사실과 미확인 사항 구분

첫 버전은 **이벤트 1개, 국내 상장사 3~5개, 화면 3개**입니다. 관계 지도에서 기업을 찾고, 기업 근거 패널에서 연결 이유와 출처를 열고, 재무 타임라인에서 수치와 공개 시점을 확인합니다. 현재 검수한 세 기업의 FY2024·FY2025 연결 매출액을 표시합니다. 처음 보는 사용자의 시연 관찰은 연기됐습니다.

연결선에 `공시에서 확인`, `보도에서 언급`, `AI 후보·검토 필요`, `공개 자료로 확인 불가`를 표시합니다. 이번 데모에서는 사람이 원문 위치와 설명을 대조한 샘플을 사용합니다. 기술 스택은 [기획안 변경 기록](docs/project-plan.md#변경-기록)에 정리했으며 파일럿에서 Blackwell 공개와 국내 기업 3곳을 선정했습니다.

## 저장소 구조

| 경로 | 역할 |
|---|---|
| [docs/](docs/README.md) | 실행 기획안, 파일럿 작업표, 최초 기획 초안 |
| [pipeline/](pipeline/README.md) | `collect/` 원문 수집 → `extract/` 후보 추출 → `review/` 원문·수치 검수 |
| [web/](web/README.md) | `map/` 관계 지도, `evidence/` 기업 근거 패널, `timeline/` 재무 타임라인 |
| [data/](data/README.md) | 파일럿 데이터의 저장·커밋 기준 |
| [evaluation/](evaluation/README.md) | `accuracy/` 데이터·AI 정확성, `usability/` 목록과 관계 지도 비교 |
| [tests/](tests/README.md) | 기업 식별, 출처 추적, 재무·시점 검증에 대한 자동화 테스트 |

세부 완료 기준과 8주 일정은 [실행 기획안](docs/project-plan.md)에 있습니다. 파일럿 선정과 확인 결과는 [1주차 파일럿 작업표](docs/pilot.md)에 기록합니다.
