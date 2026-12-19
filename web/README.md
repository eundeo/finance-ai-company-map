# 웹 화면

[실행 안내](../README.md)에 따라 루트에서 서버를 시작한다. [진입 화면](index.html)과 [선택 처리](app.js)는 검수 JSON 한 건에서 이벤트·기업·관계·근거·문서를 ID로 연결한다. [지도와 목록](map/views.js)은 같은 [근거 패널](evidence/panel.js)을 사용한다.

지도는 [d3-hierarchy 3.1.2 배포본](https://registry.npmjs.org/d3-hierarchy/-/d3-hierarchy-3.1.2.tgz)의 `dist/d3-hierarchy.min.js`와 [ISC 라이선스](vendor/d3-hierarchy.LICENSE)를 함께 보관한다. 트리 배치는 D3가 계산하고 SVG 링크로 선과 기업을 선택한다. 라이브러리가 로드되지 않으면 목록으로 전환한다.

| 디렉터리 | 화면 |
|---|---|
| [map/](map/README.md) | 이벤트 선택과 기업 후보 탐색, 연결선의 근거 상태 표시 |
| [evidence/](evidence/README.md) | 관계 설명, 근거 문장과 원문 위치 확인 |
| [timeline/](timeline/README.md) | S4 예정 · 재무 대상 기간과 공개 시점, 출처가 있는 수치의 비교 |

첫 화면은 [파일럿](../docs/pilot.md) 사례로 점검한다. 확인할 사용자 과제와 완료 기준은 [실행 기획안](../docs/project-plan.md#첫-데모-완료-기준)에 있다.
