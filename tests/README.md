# 테스트

저장소 루트에서 `python -m pytest -q`를 실행한다. [S2 데이터 테스트](test_data.py)는 T-A·T-B·T-D·T-E를 다룬다. [S3 화면 테스트](test_web.py)는 T-C와 T-B 화면 표시, 문구 검사, 키보드와 주소 이동, 실패 조건을 검증한다. [S4 화면 테스트](test_timeline.py)는 T-D·T-E와 증감률, 390px 탐색을 확인한다. S3과 S4는 [공통 서버와 브라우저](conftest.py)를 사용한다.

[설치 안내](../README.md)에 따라 테스트 의존성과 Chromium 또는 Chrome을 준비한다. pytest가 임시 로컬 서버를 열고 종료한다. 기본값은 Playwright Chromium이며 설치 경로가 없으면 Chrome을 사용한다. 실제 외부 원문 접속은 [S3 보고서](../docs/dev/S3-지도/report.md)처럼 별도 확인한다.

```sh
python -m pytest -q tests/test_web.py
python -m pytest -q tests/test_web.py -k test_no_causal_claims
# 기존 발표용 PNG를 갱신할 때만 실행
S3_CAPTURE=1 S3_BROWSER=chrome python -m pytest -q tests/test_web.py
```

## S4 재현

기본 실행은 로컬 [파일럿 공시 대조표](../docs/pilot.md)와 S2 Python 함수가 기준이다. 가상 정정과 비교 불가 사례는 브라우저 요청에만 주입한다. 마지막 명령은 인터넷 연결과 DART 사이트의 현재 문서 구조에 의존하며 실제 사업보고서 6건의 요약재무정보 매출액을 대조한다.

```sh
python -m pytest -q tests/test_timeline.py
# 발표용 PNG 8장을 다시 저장할 때만 실행
S4_CAPTURE=1 S3_BROWSER=chrome python -m pytest -q tests/test_timeline.py
# 선택 사항 · DART 원문 확인
S4_DART=1 S3_BROWSER=chrome python -m pytest -q tests/test_timeline.py -k growth_rate_matches_source
```

## 시나리오

- 동명 기업과 자회사·모회사를 올바른 기업 식별자로 연결한다.
- 네 가지 근거 상태가 관계의 검수 결과와 일치한다. 검수한 원문 위치가 있는 공시 근거에 `공시에서 확인`을 표시한다.
- 관계 지도에서 선택한 연결의 근거 패널을 열고 올바른 원문 위치를 찾을 수 있다.
- 기준일 이후 공개된 공시와 정정 내용이 이전 시점 조회에 포함되지 않는다.
- 집계 기간, 재무제표 종류, 단위가 다른 재무 수치는 비교 가능 여부를 올바르게 표시한다.
