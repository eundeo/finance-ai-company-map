# S2 스키마 필드 목록

[schema.json](schema.json)에서 자동 생성한다. `python -m pipeline.review.schema_docs`로 갱신한다.
모든 객체는 명시된 키만 허용한다. 필수 키의 값도 형식에 null이 있으면 비울 수 있다.

| 객체 | 필드 | 필수 | 형식 또는 허용값 |
|---|---|---|---|
| sample | `correction_note` | 예 | `text` |
| sample | `companies` | 예 | `company 목록 (최소 1개)` |
| sample | `events` | 예 | `event 목록 (최소 1개)` |
| sample | `documents` | 예 | `document 목록 (최소 1개)` |
| sample | `evidence` | 예 | `evidence 목록 (최소 1개)` |
| sample | `relations` | 예 | `relation 목록 (최소 1개)` |
| sample | `financials` | 예 | `financial 목록 (최소 1개)` |
| 공통 형식 | `text` | — | `\S` |
| 공통 형식 | `date` | — | `date` |
| 공통 형식 | `url` | — | `^https://[a-zA-Z0-9.-]+/\S+$` |
| 공통 형식 | `corp` | — | `^[0-9]{8}$` |
| company | `id` | 예 | `corp` |
| company | `name` | 예 | `text` |
| company | `stock_code` | 예 | `^[0-9]{6}$ / null` |
| company | `name_history` | 예 | `text 목록 (최소 0개) / null` |
| event | `id` | 예 | `text` |
| event | `title` | 예 | `text` |
| event | `type` | 예 | `text` |
| event | `occurred_on` | 예 | `date` |
| event | `source_ids` | 예 | `text 목록 (최소 1개)` |
| event | `description` | 예 | `text` |
| document | `id` | 예 | `text` |
| document | `type` | 예 | `사업보고서 / 정기주주총회 결과 / 기사 / 발표 / 제품 사양` |
| document | `provider` | 예 | `text` |
| document | `url` | 예 | `url` |
| document | `published_on` | 예 | `date / null` |
| document | `collected_on` | 예 | `date` |
| document | `receipt_no` | 예 | `^[0-9]{14}$ / null` |
| document | `company_id` | 예 | `corp / null` |
| document | `corrects_id` | 예 | `text / null` |
| evidence | `id` | 예 | `text` |
| evidence | `document_id` | 예 | `text` |
| evidence | `original_text` | 예 | `text / null` |
| evidence | `location` | 예 | `text / null` |
| evidence | `location_url` | 예 | `url / null` |
| review | `result` | 예 | `확인 / 검수 전 / 확인 불가` |
| review | `reviewer` | 예 | `text / null` |
| review | `reviewed_on` | 예 | `date / null` |
| relation | `id` | 예 | `text` |
| relation | `from_id` | 예 | `text` |
| relation | `to_id` | 예 | `corp` |
| relation | `type` | 예 | `사업 영위 / 공개된 계약·투자 / 보도상 관련성 / 추정된 영향` |
| relation | `description` | 예 | `text` |
| relation | `evidence_ids` | 예 | `text 목록 (최소 0개)` |
| relation | `status` | 예 | `공시에서 확인 / 보도에서 언급 / AI 후보·검토 필요 / 공개 자료로 확인 불가` |
| relation | `review` | 예 | `review` |
| relation | `open_question` | 예 | `text / null` |
| financial | `id` | 예 | `text` |
| financial | `company_id` | 예 | `corp` |
| financial | `account` | 예 | `text` |
| financial | `amount` | 예 | `integer / null` |
| financial | `currency` | 예 | `^[A-Z]{3}$` |
| financial | `unit` | 예 | `text` |
| financial | `statement` | 예 | `연결 / 별도` |
| financial | `period_start` | 예 | `date` |
| financial | `period_end` | 예 | `date` |
| financial | `basis` | 예 | `누적 / 당기` |
| financial | `document_id` | 예 | `text` |
| financial | `version` | 예 | `원본 / 정정` |
| financial | `location` | 예 | `text` |
| financial | `pending_at_filing` | 예 | `boolean / null` |
| financial | `approval_document_id` | 예 | `text / null` |
