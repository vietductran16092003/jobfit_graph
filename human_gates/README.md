# human_gates/README.md — Cổng người

Lớp **7 · Cổng người** của jobfit-graph (tách khỏi `verifiers/README.md` vì đây là cổng do
NGƯỜI mở, không phải code — khác mục đích, khác tần suất).

| Cổng | Chặn cái gì | Ai mở | Tần suất |
|---|---|---|---|
| `evidence_gate` (xem `verifiers/README.md`) | Kết luận dựa trên dữ liệu chưa đủ | Code, theo ngưỡng | Mỗi lần chạy, không chờ người |
| Human gate | Báo cáo chưa duyệt lọt ra ngoài | Bạn, bằng cách đọc & xác nhận | Một lần ở cuối, bắt buộc chờ |
| Cổng duyệt profile từ CV (28/10/2026) | `profile.yml` Claude chép từ CV được dùng làm bằng chứng khi bạn chưa xem | Bạn, bằng cách đọc/sửa rồi OK → `review_status: "đã duyệt"` | Mỗi lần bạn gửi CV mới, ở đầu lượt chạy, bắt buộc chờ — xem `SKILL.md §0.2` |

## Luồng

```
[synthesis] → ghi nháp vào runs/<run_id>/outputs/pending/
    ↓
BẠN đọc, xác nhận các mục ask_user còn thiếu (nếu có)
    ↓
Trả lời được ghi vào runs/state/confirmations.yml (giữ nguyên qua mọi lần chạy)
    ↓
Coi file trong outputs/pending/ là kết quả cuối
```

Hệ thống không tự "publish" hay tự gửi thông tin ra ngoài. `SendUserFile`/`present_files` chỉ
gửi **đúng một file**: báo cáo Excel `<từ-khoá>_<ngày-quét>.xlsx`. Mọi file khác (`job-store.json`,
`anchors_loop*.json`, `doc-fingerprints.json`, `confirmations.yml`...) ở lại trong `runs/` làm
cache cho lần chạy sau — không gửi cho bạn trừ khi bạn chủ động yêu cầu xem một file cụ thể để
debug.

## Cổng duyệt profile từ CV

Khi bạn gửi CV PDF, Claude chép thông tin vào `profile.yml` (mọi mục kèm `CV: <trích nguyên văn>`,
`scripts/cv_ingest.py check` đã xác nhận trích dẫn có thật trong CV) rồi **gửi `profile.yml` cho
bạn và dừng** — đây là ngoại lệ duy nhất của quy tắc "chỉ gửi một file Excel". Chưa quét việc
cho tới khi bạn OK. Lượt chạy không có người (theo lịch) thì dừng hẳn ở cổng này.

## Nếu có `pending_questions`

Hỏi bạn gộp lại (một lần, không hỏi rải rác từng câu) — hoặc để trống cột D sheet "Cần bạn xác
nhận" nếu bạn đang vắng mặt lúc chạy. Đừng tự trả lời hộ.

## `outputs/human-ok/`

Không có bước "move file" bắt buộc như tài liệu tham chiếu (jobfit-graph chỉ có một file
output, không có khay chờ nhiều loại tài liệu) — nhưng nếu bạn muốn giữ lại một báo cáo đã
duyệt tách khỏi các bản nháp cũ, tự tạo `runs/<run_id>/outputs/human-ok/` và move file vào đó;
hệ thống không tự làm việc này.
