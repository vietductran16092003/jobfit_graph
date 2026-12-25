# jobfit-graph

Skill cho Claude: cào tin tuyển dụng **DevOps, DevSecOps, IT Support, IT Helpdesk, UX/UI**, lọc theo
phạm vi địa lý (Hà Nội, Đà Nẵng, ~100km quanh hai thành phố, hoặc remote), so với hồ sơ kinh nghiệm
cá nhân để chấm độ phù hợp, rồi xuất báo cáo Excel.

## Nó làm gì

- Quét 7 nguồn: ITviec, TopCV, Indeed, VietnamWorks, LinkedIn, nhóm/forum công khai, và **trang
  tuyển dụng của chính công ty** (`careers`).
- Chấm 3 trục độc lập: `skills_axis`, `experience_axis`, `context_axis`. Mọi mục "khớp" đều phải
  kèm `evidence_refs` trỏ về đúng dòng trong `profile.yml` — không có bằng chứng thì không được
  tính là khớp.
- Tách hai con số, **không gộp**: `match_confidence` (kết luận đáng tin đến đâu) và
  `opportunity_score` (có đáng đầu tư thời gian không).
- Xuất Excel: sheet `Tin còn hạn`, `Chưa rõ hạn`, `Khoảng trống kỹ năng`, `Cần bạn xác nhận`,
  `Tổng quan` (6 anchor + biểu đồ).

## Nguyên tắc thiết kế

1. **Không suy diễn kinh nghiệm người dùng.** Chỉ đọc `profile.yml` và `confirmations.yml`. Kỹ năng
   JD yêu cầu mà hồ sơ không nhắc tới được gọi là *"chưa thể hiện trong hồ sơ"*, không phải
   *"không biết"*.
2. **Degrade visibly.** Trang chặn thì ghi `blocked_by_site` và dừng — không lách captcha, không
   giả đăng nhập.
3. **Không tin cache cũ.** JD lấy từ bản lưu quá 30 ngày bị gắn `stale_cache` và loại khỏi bảng
   xếp hạng; xác minh lại ở trang careers của công ty.
4. **Code tính, model không tự đếm.** `reducer.py` đếm anchor, `fit_score.py` tính điểm,
   `export_excel.py` sinh lời khuyên theo bảng cố định ở `rubric/fit-rubric.md`.
5. **Chỉ người dùng được duyệt.** Skill không tự publish; báo cáo nằm ở `outputs/pending/` cho tới
   khi người dùng duyệt.

9 frozen rule đầy đủ: `constraints/frozen-rules.md`.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `SKILL.md` | Quy trình thi hành từng bước |
| `graph-spec.md` | Đặc tả bài toán, domain, nguồn, node contract (§0 là bản đồ cấu trúc) |
| `schema/` | `JobRequirement`, `FitAssessment`, vòng đời state |
| `rubric/` | Công thức chấm điểm, bảng lời khuyên/đánh giá |
| `scripts/` | `reducer.py`, `fit_score.py`, `export_excel.py`, `cv_ingest.py` |
| `verifiers/` | 11 check trước khi báo cáo tới tay người dùng |
| `failure_policies/` | Xử lý từng kiểu lỗi theo node |
| `constraints/` | Frozen rules, ngân sách token, ngưỡng |
| `docs/` | Tài liệu kiến trúc, hướng dẫn dùng, taxonomy địa lý & kỹ năng |
| `assets/` | Template `profile.yml`, `confirmations.yml` |

## Dùng thế nào

1. Copy `assets/profile.template.yml` thành `profile.yml` và điền kinh nghiệm — hoặc đưa CV PDF để
   skill chép giúp (`scripts/cv_ingest.py`), rồi **tự duyệt** trước khi quét.
2. Gọi skill kèm từ khoá, ví dụ `jobfit-graph tìm job IT Support ở Hà Nội`.
3. Nhận file Excel `<từ-khoá>_<ngày-quét>.xlsx`, trả lời các câu ở sheet `Cần bạn xác nhận` để lượt
   sau chấm chính xác hơn.

`profile.yml` và thư mục `runs/` **không được commit** — xem `.gitignore`.
