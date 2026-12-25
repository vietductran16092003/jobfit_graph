# reducers/README.md — Reduce bằng code

Lớp **6 · Reduce bằng code** của jobfit-graph. Việc nào code làm được thì không để model làm —
model tự đếm số liệu quyết định độ tin cậy của chính nó là một vòng lặp tự tham chiếu nguy
hiểm. Hai script thực thi lớp này nằm ở `scripts/`.

## `scripts/reducer.py`

| Subcommand | Chạy khi | Việc | Vì sao không để model làm |
|---|---|---|---|
| `phase1` | Sau `source_worker` + `extractor` + `data_quality_verifier` xong một đợt | Dedupe theo `content_hash` (xem `schema/job-requirement.md`), carry-forward job cũ **trong cùng lần chạy**, đếm `Jobs_Found`/`Jobs_Readable`/`JD_Completeness`, đếm `jobs_excluded_by_location`, tính 3 metric tiến độ loop | So chuỗi băm và đếm là việc của code — model đọc nhầm hai tiêu đề gần giống nhau |
| `phase2` | Sau `fit_comparator` (3 trục) + `fit_verifier` xong | Đếm `Evidence_Readiness`/`Fit_Coverage`, ghi `anchors_loop<n>.json` cuối cùng của đợt | Như trên |

Thứ tự chạy có ý nghĩa, không tuỳ ý: `phase1` **luôn chạy trước** `fit_comparator`, vì
`fit_comparator` cần đọc trên store đã dedupe; `phase2` chỉ chạy **sau khi** cả 3 trục đã gắn
field `fit` vào job-store — `Evidence_Readiness`/`Fit_Coverage` chỉ có nghĩa sau bước đó.

## `scripts/export_excel.py`

Không chỉ định dạng Excel — ba hàm trong file này thực thi phần "reduce bằng code" của
**rubric** (xem `rubric/fit-rubric.md`), vì để model tự viết câu lời khuyên/đánh giá tự do dễ
vô tình phạm frozen rule #1 hoặc #8 (`constraints/frozen-rules.md`):

| Hàm | Việc | Vì sao không để model làm |
|---|---|---|
| `conf_label` | Gán nhãn Cao/Vừa/Thấp/Không rõ cho `match_confidence` | Ngưỡng cố định, không phải cảm nhận |
| `priority_tier_for` | Gán nhãn Mức ưu tiên theo bảng gain×effort | Model tự chấm sẽ chấm cao cho tin nó vừa đọc xong |
| `advice_for` | Sinh câu `advice` theo bảng quy tắc cố định | Lời khuyên tự do dễ phạm rule #8 |
| `assessment_for` | Sinh câu `assessment` theo mẫu cố định | Đánh giá tự do dễ phạm rule #1 |
| `aggregate_skill_gaps` | Tính + gộp sheet "Khoảng trống kỹ năng" theo `docs/skill-taxonomy.yml` (cùng kỹ năng khác cách viết · cùng nhóm · cùng tên khác domain), đếm theo số tin khác nhau | Model tự gộp/đếm dễ đếm trùng một tin ở nhiều kỹ năng cùng nhóm |

Script cũng tự lọc `location_in_scope = false` và `expired_suspect = true` khỏi Sheet "Tin tuyển
dụng", đếm số bị lọc, sắp sẵn bảng và tự đặt tên file `<từ-khoá>_<ngày-quét>.xlsx` — Claude
không cần tự lọc/sắp/đặt tên trước khi ghi `export_input.json`.

## `scripts/cv_ingest.py` (28/10/2026)

Phần code của luồng CV → `profile.yml` (`SKILL.md §0.2`): `extract` (đọc PDF, báo CV dạng ảnh),
`archive` (chuyển profile cũ vào `runs/_archive/`, không xoá), `check` (mọi `evidence: "CV: …"`
phải có nguyên văn trong CV). Model chỉ làm việc chép vào khuôn; việc "trích dẫn có thật không"
do code kiểm, vì model tự kiểm trích dẫn của chính mình thì luôn thấy đúng.

## Đo hiệu quả

Không có "compression ratio" chính thức như tài liệu tham chiếu (jobfit-graph không có bước
đọc tài liệu lớn tương đương 46 mã) — thước đo tương đương gần nhất là `read_coverage_delta`
ở `observability/metrics.md`, cho biết mỗi đợt mở rộng phạm vi tin bao nhiêu so với carry-forward.
