# S3 관계 지도·목록·근거 패널 개발보고서

2026-12-19 KST · 개발팀원 · [승인 명세](spec.md) · [단계 목록](../README.md) · [실행 방법](../../../README.md)

**M1~M7 충족, 개발팀장 검토 대기.** 지도·목록·390px 목록에서 세 기업의 DART 해당 절을 열어 9개 경로 모두에서 원문 검색 문구를 확인했다. Reuters 게재처는 이 환경에서 HTTP 403을 반환해 [이벤트 출처](evidence/map.png)에 ‘링크 확인 필요’를 표시했다.

## 구현과 인계 처리

- R1·R2. [화면](../../../web/app.js)은 [검수 샘플](../../../data/sample/blackwell.json)만 읽는다. 이벤트 ID에서 관계의 `from_id`를 찾고 `to_id`로 기업을, `evidence_ids`와 `document_id`로 근거와 문서를 찾는다. 데이터 변경은 없다. [d3-hierarchy 3.1.2](../../../web/vendor/d3-hierarchy.min.js)와 [ISC 라이선스](../../../web/vendor/d3-hierarchy.LICENSE)를 저장소에 포함했다. 외부 요청을 차단한 Chrome에서 로컬 요청 7개만으로 목록과 지도를 열고 근거를 확인했다.
- R3·R4. [공통 패널](../../../web/evidence/panel.js)은 자체 설명을 ‘연결 이유’로, DART 검색용 짧은 문구를 별도 인용 영역에 ‘원문 검색 문구’로 표시한다. 위치·공개일·해당 절·공시 전체를 함께 제공한다. 세 관계 모두 HBM 사업 관련성에 한정한다. ‘특정 NVIDIA 제품 납품 여부와 매출 변동 원인은 확인 범위 밖’을 미확인 사항으로 표시한다.
- R5·R6. 아래 외부 링크 확인 결과를 반영했다. 발표·기사·제품 사양은 메타데이터와 링크만 표시한다. GB200 사양 공개일과 기업 정보의 종목코드·사명 이력은 ‘미확인’이다. 하단 데이터 기준일은 샘플 문서의 최종 수집일이다.
- R7·R8. [캡처 11장](evidence/)은 브라우저 본문만 저장했다. 2026-12-20 15시 보고 기한 전에 검증과 작성까지 마쳤다. 제출 마감은 2026-12-21 17시 KST다.
- R9. 원격 main `5a345f4`에서 `stage/s3-map`을 분기했다. 승인 명세와 단계 목록, S2 검토 완료를 첫 커밋 `720b624`에 반영했다. 구현·테스트는 `d806054`다. 저장소 전용 개발팀원 신원과 GitHub noreply 주소를 유지했다. 게시 경로는 사용자 결정에 따라 main 대상 PR이다.

## 완료 조건

| 항목 | 판정 | 증거 |
|---|---|---|
| M1 | 충족 | [초기 지도](evidence/map.png)에서 선택된 Blackwell 이벤트와 기업 3곳, ‘관련 기업’ 연결선 3개를 확인했다. 기업 노드는 패널의 기업 정보도 펼친다. |
| M2 | 충족 | [흑백 화면](evidence/status-grayscale.png)의 위에서부터 공시에서 확인·실선, 보도에서 언급·파선, AI 후보·검토 필요·점선, 공개 자료로 확인 불가·옅은 실선이다. 테스트에서만 가상 행을 주입했다. 배포 샘플은 세 곳 모두 공시에서 확인이다. |
| M3 | 충족 | T3-3 지도 3건에서 해당 절 문구와 공시 전체의 회사·보고서 제목을 확인했다. 아래 대조표와 연결선 클릭 테스트를 참조한다. |
| M4 | 충족 | T3-3 목록 3건도 동일한 패널·문서·위치로 연결됐다. |
| M5 | 충족 | T3-4 Chrome 390×844 터치 에뮬레이션에서 기업 3곳을 차례로 눌러 해당 절에 도달했다. 가로 넘침은 없었다. |
| M6 | 충족 | [브라우저 테스트](../../../tests/test_web.py) T3-1 `test_edge_opens_correct_evidence`는 근거 ID·위치·검색 문구·공개일·두 링크를, T3-2 `test_status_label_and_line_style`은 SVG 및 목록·패널의 실제 계산 스타일과 문구를 대조한다. |
| M7 | 충족 | T3-5 `test_no_causal_claims`에서 이벤트와 세 보기의 각 기업 정보까지 펼쳐 검사했다. 공급·납품 확정·수혜·원인·실적 증가 원인·매출 증가·납품 계약 위반 0건이다. ‘원인’이 들어간 R4의 필수 한계 문장은 전문이 정확히 일치할 때 한 번만 제외한다. |

## T3-3·T3-4 원문 대조와 캡처

2026-12-19 KST, macOS Google Chrome 159.0.8154.108에서 Playwright로 클릭·터치를 실행했다. ‘해당 절 열기’가 연 새 탭의 URL을 샘플과 대조하고 본문의 공백을 정규화해 검색했다. 아래 캡처는 원문 링크를 포함하는 앱 화면이다.

| 기업 · 접수번호 | 원문 위치 · 공개일 | 검색 문구 | 근거 패널 캡처 |
|---|---|---|---|
| SK하이닉스 [20260317000635](https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260317000635) | [II.6 → 7) HBM](https://dart.fss.or.kr/report/viewer.do?rcpNo=20260317000635&dcmNo=11132576&eleId=15&offset=231259&length=27163&dtd=dart4.xsd) · 2026-03-17 | HBM4 고객 제공 및 개발 완료 | [지도](evidence/map-00164779.png) · [목록](evidence/list-00164779.png) · [390px](evidence/mobile-00164779.png) |
| 삼성전자 [20260310002820](https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260310002820) | [II.7 → DS 메모리 사업 4분기](https://dart.fss.or.kr/report/viewer.do?rcpNo=20260310002820&dcmNo=11104488&eleId=16&offset=313859&length=41206&dtd=dart4.xsd) · 2026-03-10 | HBM 판매를 확대 | [지도](evidence/map-00126380.png) · [목록](evidence/list-00126380.png) · [390px](evidence/mobile-00126380.png) |
| 한미반도체 [20260312001230](https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260312001230) | [II.1 → 고적층 HBM 생산 장비](https://dart.fss.or.kr/report/viewer.do?rcpNo=20260312001230&dcmNo=11116582&eleId=10&offset=117193&length=2172&dtd=dart4.xsd) · 2026-03-12 | HBM TC(Thermal Compression) 본더 | [지도](evidence/map-00161383.png) · [목록](evidence/list-00161383.png) · [390px](evidence/mobile-00161383.png) |

같은 날 별도 접속한 샘플 URL 13개 중 DART 해당 절 3개와 문서 7개(사업보고서 6개·주총 결과 1개), [NVIDIA 발표](https://nvidianews.nvidia.com/news/nvidia-blackwell-platform-arrives-to-power-a-new-era-of-computing/), [GB200 사양](https://www.nvidia.com/en-eu/data-center/gb200-nvl72/#specifications)은 HTTP 200이었다. [Reuters 게재본](https://ca.investing.com/news/economy/nvidia-ai-developer-conference-kicks-off-with-new-chips-in-focus-3309462)은 HTTP 403으로 본문을 확인하지 못했다. 링크를 유지하고 확인 필요 표시를 붙였다. 응답 상태는 확인일 기준이며 실시간 감지는 하지 않는다.

## 실행 결과와 실패 조건

Python 3.9.6, Playwright 1.51.0, 로컬 Chrome에서 실행했다. 재현 방법은 [테스트 안내](../../../tests/README.md)에 있다. 자동 테스트는 외부 사이트 가용성에 의존하지 않는다.

```text
$ python -m pipeline.review.validate
companies=3 events=1 documents=10 evidence=3 relations=3 financials=6
오류 0건, 끊긴 참조 0건
$ python -m pytest -q tests/test_web.py
8 passed
$ python -m pytest -q
31 passed in 6.13s
```

- 기존 23개와 화면 8개가 통과했다. Playwright 전용 Chromium이 없는 환경에서 기본 실행이 실패해 설치된 Chrome으로 전환하도록 수정하고 다시 실행했다.
- 실제 곡선과 레이블 클릭, Tab·Enter로 선과 기업 선택, 원문 링크까지 포커스 이동, Esc로 닫기와 포커스 복귀, 보기 전환·새로고침·뒤로·앞으로 이동을 확인했다. 잘못된 주소에서는 안내와 유효한 기본 화면을 표시한다.
- 404·잘못된 JSON·끊긴 근거 ID는 데이터 오류를 표시한다. 그래프 라이브러리 요청을 차단하면 목록으로 전환되고 두 링크를 사용할 수 있다.

## 차이·한계와 이관

- 5절 목표인 선 확장 효과, 키보드 탐색, 이벤트·보기·관계를 담은 주소를 적용했다. 동작 줄이기 설정에서는 효과를 끈다. 660px 이하는 지도 주소도 목록으로 열며 기업 정보 접힘 여부는 주소에 저장하지 않는다. 공유하려면 수신자도 같은 사이트나 로컬 서버에 접근할 수 있어야 한다.
- M1~M7 미완료 항목은 없다. Chrome 이외 브라우저와 실물 휴대전화는 미검증이다. 한 이벤트와 1단계 관계에 맞춘 배치다. 추가 기업·다단계 탐색·사용자 평가는 이번 범위에서 제외했다.
- S4는 S2의 기준일·비교 규칙으로 재무 타임라인을 구현한다. S3 수집일과 재무 조회 기준일을 구분한다. S8에서는 위 지도·목록·390px 캡처를 사용하고 흑백 그림은 테스트용임을 명시한다. 외부 원문에는 인터넷이 필요하며 Reuters 링크는 발표 환경에서 재확인한다.
