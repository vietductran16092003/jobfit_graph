# schema/run-state.md — Schema các file state trên đĩa

Lớp **4 · Schema**. Trả lời: "state của jobfit-graph nằm ở đâu, tuổi thọ bao lâu, ai được ghi?"
Mượn nguyên khái niệm "ba loại state, ba tuổi thọ" từ tài liệu tham chiếu SA-KT-01 §3 — đây là
khái niệm trung tâm để hiểu vì sao cache/dọn dẹp hoạt động như ở `runs/README.md`.

## Ba loại state

| Loại | Ở đâu | Tuổi thọ | Cho phép làm gì |
|---|---|---|---|
| Chuẩn dùng chung | `graph-spec.md`, `rubric/`, `constraints/`, `schema/`, `assets/*.template.yml` | Đổi khi bạn sửa thiết kế | So sánh chéo giữa các lần chạy |
| Sự thật hiện tại (trong 1 lần chạy) | `runs/state/job-store.json`, `runs/state/doc-fingerprints.json` | Tích luỹ **trong 3 đợt của cùng một lần chạy**; khi bắt đầu lần chạy mới thì được COPY sang `runs/_archive/<run_id_cũ>/` rồi mới xoá khỏi `runs/state/` (SỬA 15/12/2026 — xem `runs/README.md`) | Carry-forward giữa 3 đợt, KHÔNG carry-forward giữa các lần chạy khác nhau (xem `runs/README.md`) |
| Hồ sơ & câu trả lời đã xác nhận | `profile.yml`, `runs/state/confirmations.yml` | Giữ nguyên qua mọi lần chạy, KHÔNG bị xoá khi dọn kết quả cũ. Ngoại lệ: gửi CV PDF → `profile.yml` cũ chuyển sang `runs/_archive/profile-<ngày>.yml`, file mới tạo từ CV (`SKILL.md §0.2`); `confirmations.yml` vẫn giữ. `runs/state/cv_text.txt` = text trích từ CV gần nhất, dùng để kiểm trích dẫn | Không phải hỏi lại một câu đã xác nhận, dù đã xoá job-store |
| Lịch sử một lần chạy | `runs/<run_id>/` | Bất biến sau khi ghi, bị dọn/lưu trữ khi bắt đầu lần chạy mới | Tính delta 3 metric tiến độ, resume run bị ngắt |
| Trạng thái từng ô (MỚI) | `runs/<run_id>/cell-status.json` | Reset về `pending` khi bắt đầu MỖI đợt trong lần chạy, ghi đè liên tục trong đợt đó | Biết chính xác ô nào đã xong/đang dở/lỗi khi resume — xem mục dưới |

## `job-store.json`

```
{ "run_id": "...", "jobs": { "<content_hash>": <JobRequirement + fit + location_in_scope ...> } }
```

Khoá theo `content_hash` (xem `schema/job-requirement.md`) để dedupe. Ghi bởi
`scripts/reducer.py` — model không tự ghi tay.

## `doc-fingerprints.json`

Danh sách `content_hash` + trạng thái từng JD đã cào ở lần chạy hiện tại, dùng để carry-forward
giữa 3 đợt trong cùng một lần chạy (xem cạnh liên-run ở `graph-spec.md §5`).

## `confirmations.yml`

```yaml
answers:
  - asked_for_skill: "Terraform"
    domain: devops
    your_answer: "chưa dùng thật, chỉ đọc qua tài liệu"
    counts_as_evidence: false
    run_id: "2026-09-04-r01"
```

Do hệ thống tự ghi khi bạn trả lời một `pending_question` — KHÔNG tự sửa tay. Định dạng mẫu ở
`assets/confirmations.template.yml`.

## `anchors_loop<n>.json`

Ghi bởi `scripts/reducer.py` — 6 anchor + `jobs_excluded_by_location` + 3 metric tiến độ loop
của đợt đó, xem `observability/metrics.md`.

## `cell-status.json` (MỚI — resume cấp ô, không phải cấp JD)

Trả lời câu system-audit trả lời bằng `run.yml` (SA-KT-01, nguyên tắc "ghi trạng thái trước
khi hành động"): **nếu lần chạy bị ngắt giữa chừng, ô domain×source nào đã xong, ô nào đang
làm dở?** `doc-fingerprints.json`/`job-store.json` ở trên cho biết JD nào đã đọc — nhưng không
nói được ô nào trong 30 ô (`graph-spec.md §3`) chưa từng được `source_worker` mở tới, khác
với ô đã mở nhưng chưa ghi xong kết quả. Hai tình huống đó cần xử lý resume khác nhau, nên cần
một file riêng ở cấp ô, tách khỏi cache theo JD.

```json
{
  "run_id": "2026-09-08-r01",
  "loop": 2,
  "cells": {
    "devops:itviec":   { "status": "done",    "loop": 1, "updated_at": "2026-09-08T09:12:00+07:00" },
    "ux_ui:linkedin":  { "status": "running", "loop": 2, "updated_at": "2026-09-08T09:14:30+07:00" },
    "it_support:topcv":{ "status": "failed",  "loop": 1, "updated_at": "2026-09-08T09:10:05+07:00" },
    "devsecops:indeed":{ "status": "pending", "loop": 2, "updated_at": null }
  }
}
```

Khoá `<domain>:<source>` — đúng 30 ô tối đa mỗi đợt theo `graph-spec.md §2`. Bốn trạng thái:

| `status` | Nghĩa | Khi resume coi là gì |
|---|---|---|
| `pending` | Đợt hiện tại chưa giao ô này cho `source_worker` | Chạy bình thường |
| `running` | `source_worker` đã nhận ô, CHƯA ghi xong `JobPostingRaw[]`/`fetch_status` | Lần chạy trước bị ngắt giữa ô này — **chạy lại từ đầu ô đó**, không carry-forward một phần, không coi là `done` |
| `done` | `source_worker` → `extractor` → `data_quality_verifier` đã xong, đã ghi vào `job-store.json` | Bỏ qua, không đọc lại |
| `failed` | Đã thử và xác định `fetch_status=blocked_by_site` hoặc lỗi không tự phục hồi | Thử lại một lần nữa ở đợt kế tiếp (`failure_policies/per-node.md`), trừ khi đã `failed` đủ 3 đợt |

**Ghi TRƯỚC khi hành động, không ghi sau:** `intake` set toàn bộ ô của đợt đang bắt đầu thành
`pending`; ngay trước khi gọi `source_worker` cho một ô, ghi ô đó thành `running` — rồi mới
gọi. Chỉ sau khi `extractor` + `data_quality_verifier` xong cho ô đó mới ghi `done`. Nếu ghi
`running` sau khi gọi (hoặc bỏ qua bước ghi này), một lần chạy bị ngắt giữa chừng sẽ để lại ô
ở trạng thái `pending` giả — trông như chưa từng chạy dù thực ra đã tốn token mở dở trang.

Ai ghi file này: `intake` (khởi tạo `pending` mỗi đợt mới) và `source_worker` (tự cập nhật
`running`→`done`/`failed` cho đúng ô mình phụ trách) — không ghi bởi node khác, không ghi tay.
