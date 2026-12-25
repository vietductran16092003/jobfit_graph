# rubric/fit-rubric.md — Rubric chấm độ phù hợp

Lớp **3 · Rubric** của jobfit-graph (tương ứng `safety-stability-rubric.md` /
`performance-rubric.md` trong SA-KT-01 §2). Trả lời: "chấm độ phù hợp và xếp ưu tiên theo tiêu
chuẩn nào?" — tách khỏi `graph-spec.md` để node contract ở đó không lẫn với công thức chấm
điểm. Nguồn sự thật kiến trúc vẫn là `graph-spec.md`; các node `fit_comparator`/`synthesis`
đọc rubric này để biết cách tính `match_confidence`, `opportunity_score`, `advice`,
`assessment` — không tự nghĩ ra công thức khác.

## 1. Hai mô hình xếp hạng, không được trộn

> **Ai tính các con số này:** `scripts/fit_score.py` (MỚI 15/12/2026), không phải Claude. Rubric
> này mô tả công thức; script là nơi thi hành duy nhất. Claude chỉ gắn `fit` (3 trục,
> `matched[]`/`missing[]`/`ask_user[]` kèm `evidence_refs`) rồi chạy script. Tự tính tay là lỗi
> thi hành: cùng một dữ liệu phải ra cùng một con số ở mọi lượt chạy.

- **`match_confidence` (0–100%, theo JD)** — trả lời "kết luận này đáng tin đến đâu": tỷ lệ
  field trong `FitAssessment` có `evidence_refs` hợp lệ trỏ tới `profile.yml`/`confirmations.yml`
  (xem `schema/fit-assessment.md`), trên tổng số field đã chấm được (`matched` + `missing`;
  field `route: ask_user` KHÔNG nằm trong mẫu số vì chưa chấm được). Không có bằng chứng →
  không được là `high`, mặc định `medium`, không tự chọn `low`.
  `null` khi không chấm được yêu cầu nào của nhà tuyển dụng (chỉ có trục context) — JD đọc dở
  mà hiện "100%" là sai, xem `scripts/fit_score.py:score_one`.
  **Nhãn hiển thị** (chỉ để đọc nhanh, số % vẫn giữ nguyên bên cạnh):
  `≥80% → "Cao"` · `50–79% → "Vừa"` · `<50% (có số) → "Thấp"` · `null → "Không rõ"`.

- **`opportunity_score` (theo JD)** — trả lời "nên ưu tiên gì": `(gain × match_confidence) ÷
  effort`. `gain` = mức khớp yêu cầu bắt buộc, tính trên `skills_axis` + `experience_axis` (không tính
  `context_axis` vì đó là mong muốn cá nhân): `≥75% khớp → cao`, `50–74% → vừa`, `<50% → thấp`; `effort` = số gap cần bổ
  sung hồ sơ trước khi apply (`0–1 gap → thấp`, `2–3 gap → vừa`, `≥4 gap → cao`). Số gốc **tự
  thực thi**, không phải thang trưởng thành, không so được với `match_confidence`.

  **Nhãn hiển thị "Mức ưu tiên"** (Excel hiện nhãn này làm cột chính — xem
  `scripts/export_excel.py:priority_tier_for`):

  | gain | effort | Mức ưu tiên |
  |---|---|---|
  | cao | thấp | **Cao** |
  | cao | vừa | Trung bình |
  | vừa | thấp | Trung bình |
  | vừa | vừa | Trung bình |
  | (bất kỳ) | cao | Thấp |
  | thấp | (bất kỳ) | Thấp |

  Nếu `match_confidence = null`, Mức ưu tiên luôn hiện **"Chưa đủ dữ liệu"** bất kể
  gain/effort — không được đoán mức ưu tiên khi chưa biết độ tin cậy.

**Luật chặn quan trọng:** Rủi ro cao (nhiều gap) nhưng `match_confidence` chưa chắc chắn thì
không được vào danh sách ưu tiên chính — đi vào mục riêng "cần đo thêm trước khi quyết".

## 2. Cột `advice` — nhãn cố định theo quy tắc, KHÔNG phải mô hình xếp hạng thứ ba

`advice` là một câu ngắn tóm tắt "nên làm gì với tin này", nhưng **do code sinh ra bằng bảng
quy tắc cố định** (`scripts/export_excel.py:advice_for` — không phải Claude tự viết lời khuyên
tự do), vì lời khuyên tự do dễ vô tình phạm frozen rule #1 (claim thiếu bằng chứng) hoặc #8
(khuyên học kỹ năng khi chưa biết baseline — xem `constraints/frozen-rules.md`). Đây là NHÃN
PHÂN LOẠI dựa trên `expired_suspect`, `match_confidence`, `skills_missing.length` đã có sẵn —
không cộng/nhân thành một con số mới, nên không vi phạm luật "không trộn hai mô hình xếp
hạng" ở mục 1.

Thứ tự áp dụng, dừng ở luật đầu tiên khớp:

| # | Điều kiện | `advice` |
|---|---|---|
| 1 | `expired_suspect = true` | "Tin có thể đã hết hạn — xác minh lại trước khi apply" |
| 2 | `match_confidence = null` | "Chưa đủ bằng chứng để đánh giá — bổ sung profile.yml hoặc trả lời câu hỏi ở sheet Cần bạn xác nhận" |
| 3 | `skills_missing.length = 0` và `match_confidence ≥ 80` | "Khớp tốt — nên ưu tiên apply" |
| 4 | `skills_missing.length` 1–2 | "Khá phù hợp — hồ sơ chưa thể hiện: <danh sách>; chuẩn bị trả lời khi phỏng vấn" |
| 5 | `skills_missing.length ≥ 3` | "Hồ sơ chưa thể hiện khá nhiều yêu cầu — bổ sung profile.yml hoặc trả lời sheet Cần bạn xác nhận trước khi apply" |

**Cách diễn đạt bắt buộc (SỬA 15/12/2026):** mục `missing` có `reason: "not_evidenced"` phải
được gọi là **"chưa thể hiện trong hồ sơ"**, không bao giờ là "bạn không biết X" hay "thiếu kỹ
năng X" — hồ sơ im lặng về một kỹ năng không chứng minh người dùng không có nó (frozen rule
#7). Đây là lý do luật cũ ở `schema/fit-assessment.md` xếp mọi thứ vào `ask_user`; cách chữa
đúng là đổi câu chữ, không phải bỏ trống cột.
| 6 | Không rơi vào luật nào ở trên | "Cân nhắc thêm — xem chi tiết ở sheet Tổng quan" |

Từ 28/10/2026 tin `expired_suspect = true` bị loại khỏi bảng trước khi tính `advice`, nên luật #1
không còn hiện trong báo cáo — giữ lại trong bảng để `advice_for` vẫn an toàn nếu được gọi riêng.

`advice` không bao giờ nói cụ thể "nên học X" — chỉ nói "chuẩn bị trả lời về X" hoặc "bổ sung
hồ sơ", vì hệ thống không biết baseline hiện tại của bạn ở kỹ năng đó (frozen rule #8).

## 3. Cột `assessment` — câu đánh giá tổng quan, cũng do code lắp ghép

`assessment` KHÔNG phải văn tự do Claude viết, mà là một câu điền vào mẫu cố định từ các số đã
có sẵn (`skills_matched`, `skills_missing`, `match_confidence`, `expired_suspect`), do
`scripts/export_excel.py:assessment_for` sinh ra:

```
"Khớp {N khớp}/{N khớp + N thiếu} yêu cầu đã nêu. Độ tin cậy đánh giá: {nhãn} ({số}%).
{Nếu có thiếu: "Còn thiếu: " + danh sách kỹ năng thiếu}{Nếu expired_suspect=true: " · Tin có
thể đã hết hạn."}"
```

Ví dụ: *"Khớp 5/7 yêu cầu đã nêu. Độ tin cậy đánh giá: Vừa (62%). Còn thiếu: Terraform,
tiếng Anh giao tiếp."*

`assessment` mô tả **hiện trạng** (khớp bao nhiêu, thiếu gì, tin cậy đến đâu); `advice` (mục
2) mô tả **nên làm gì tiếp** (apply ngay / chuẩn bị trả lời gì / bổ sung hồ sơ). Hai cột đứng
cạnh nhau trong Excel, không gộp làm một.

## 4. Muốn đổi công thức thì sửa ở đâu

Đổi ngưỡng nhãn (vd 80%→85%), đổi bảng gain×effort, hay đổi câu mẫu `advice`/`assessment`: sửa
file này trước, rồi cập nhật đúng hàm tương ứng trong `scripts/export_excel.py`
(`conf_label`, `priority_tier_for`, `advice_for`, `assessment_for`). Đổi một bên mà không đổi
bên kia là hai nguồn sự thật cho cùng một nhãn.
