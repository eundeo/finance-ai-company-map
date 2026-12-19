# 데이터

버전 관리에는 저장·재배포가 가능한 샘플, 출처 링크와 원문 위치를 포함한다. 원문 수집본은 로컬 `data/raw/`, 재생성 가능한 처리 결과는 `data/processed/`에 둔다. 두 경로는 Git에서 제외한다.

샘플에 자료를 포함하기 전에 [파일럿 작업표](../docs/pilot.md)에 출처와 이용 조건을 기록한다. 근거로 쓰는 수치에는 공시 식별자와 기간·단위·통화를 함께 남긴다.

## S2 인계

- [검수 샘플](sample/blackwell.json) · [JSON Schema](schema.json) · [자동 생성한 필드 목록](schema.md) · [검증 결과](../docs/dev/S2-데이터/report.md)
- 저장소 루트에서 의존성을 설치하고 `python -m pipeline.review.validate`를 실행한다. 오류가 있으면 종료 코드는 1이다.
- S3은 `events[].id → relations[].from_id`, `to_id → companies[].id`, `evidence_ids → evidence[].id → document_id → documents[].id`로 찾는다. 기업 ID는 앞자리 0을 포함하는 DART 고유번호 문자열이다. `original_text`는 DART 위치를 찾기 위한 짧은 검색 문구다. 전문은 `location_url`로 연결한다.
- S4의 기준 구현은 [finance.py](../pipeline/review/finance.py)다. `as_of("2026-03-12")`는 그날까지 공개한 문서 이력과 당시 유효한 수치를 반환한다. 공개일 미상 문서는 제외한다. 정정 문서는 직전 문서를 `corrects_id`로 가리키며 해당 보고서의 수치를 모두 다시 담는다. 같은 날의 정정 순서는 지원하지 않는다.
- 한미반도체 FY2025의 `pending_at_filing`은 공시 당시 사실이며 이후에도 유지한다. 주총 결과는 공개일부터 `approval_document_id`로 연결한다. 나머지 공시의 승인 전 여부, 기업 종목코드와 사명 이력은 작업표에 기록이 없어 null이다.
- `financial_comparability(left, right)`는 한 기업의 같은 계정 기준이다. 금액 null 또는 행 누락은 미공개, 나머지는 연결 구분·누적 구분·기간 길이·단위·통화까지 같아야 비교 가능하다. 완전한 달은 개월 수로, 그 외 기간은 양 끝을 포함한 일수로 비교한다.
