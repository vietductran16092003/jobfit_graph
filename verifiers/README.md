# verifiers/README.md — Verify

Lớp **7 · Verify** của jobfit-graph. Bốn "verifier"/cổng dữ liệu trong hệ thống, theo đúng thứ
tự chạy:

| Verifier/cổng | Vị trí | Loại được cái gì |
|---|---|---|
| `data_quality_verifier` | Phase 1, trước `reducer` | Gán `present`/`vague`/`stale`/`absent`; tính `expired_suspect` (`failure_policies/per-node.md`); tính `location_in_scope` (`docs/location-taxonomy.md`) |
| `fit_verifier` | Phase 2, sau `fit_comparator` | Chặn mọi claim `matched: true` không kèm `evidence_refs` — trả lỗi thi hành nếu thấy (lỗi của Claude, không phải trạng thái hợp lệ) |
| `evidence_gate` | Phase 2 | Route `full`/`degraded`/`halt` riêng từng trục — xem `schema/fit-assessment.md` |
| `report_verifier` | Cuối, trước khi cho người đọc | 11 check dưới đây |

## `report_verifier` — 11 check trước khi coi báo cáo là bản nháp hoàn chỉnh

1. Đủ 6 anchor + 3 metric tiến độ ở đầu báo cáo.
2. Không JD nào có `fetch_status ≠ ok` (kể cả `stale_cache` — xem `failure_policies/per-node.md`
   §2b) mà vẫn xuất hiện trong bảng xếp hạng. Từ 15/12/2026 `scripts/export_excel.py` tự lọc và
   đếm vào `jobs_excluded_unreadable`; check này là để đọc lại cảnh báo script in ra, không
   phải để lọc tay.
2a. Sheet `Tin còn hạn` KHÔNG chứa tin nào `expired_suspect = null`: tin không ghi hạn phải nằm
   ở sheet `Chưa rõ hạn` (SỬA 15/12/2026). Ngược lại, sheet `Chưa rõ hạn` không được chứa tin
   `expired_suspect = true` hay `false`. Script tự tách; check này là đọc lại `jobs_in_table` và
   `jobs_unknown_deadline` xem có khớp số tin thực tế không.
2b. Mọi tin có `match_confidence ≥ 75` mà `deadline_date` trống đều đã được xác minh ở nguồn
   `careers` (trang tuyển dụng của chính công ty) — không để tin fit cao, không rõ còn hạn, nằm
   trong top khuyến nghị mà chưa ai kiểm. Ngưỡng ở `constraints/budget.yml`
   (`careers_verify_min_confidence`).
2c. Các con số `match_confidence`/`opportunity_score` trong báo cáo là output của
   `scripts/fit_score.py` ở lượt chạy này, không phải số Claude tự tính.
3. `match_confidence` và `opportunity_score` không bị gộp thành một cột duy nhất.
4. Mọi `FitAssessment` có `matched: true` phải có `evidence_refs` không rỗng.
5. Sheet "Cần bạn xác nhận" liệt kê đúng danh sách `ask_user` chưa trả lời.
6. Không đề xuất "nên học kỹ năng X" ở JD chưa biết baseline hiện tại (frozen rule #8).
7. `run_id` và ngày giờ khớp giữa Excel và log tiến độ đã hiện lúc chạy.
8. `content_hash` của JD đổi giữa hai đợt thì bắt buộc bị đọc lại (không dùng `FitAssessment` cache).
9. Mỗi dòng "Tin tuyển dụng" hiện ngày đăng và hạn nộp ở hai cột riêng (không còn cột ngày
   bắt đầu nộp — bỏ 28/10/2026) và địa chỉ đầy đủ nếu JD có ghi — không gộp chung một ô "Ngày".
10. Không có JD nào `location_in_scope = false` hoặc `expired_suspect = true` lọt vào bảng xếp
    hạng chính; số đã lọc được đếm vào `jobs_excluded_by_location` / `jobs_excluded_expired`
    và hiện ở Sheet 1. Tin `expired_suspect = null` (không ghi hạn) phải còn trong bảng.
11. Nếu đây là một lần chạy mới (không phải resume), báo cáo phải nêu rõ đã dọn kết quả của
    lần chạy trước (`runs/README.md`) — không được để người dùng tưởng nhầm là dữ liệu cộng
    dồn âm thầm.

## Mẫu lặp lại: verifier không nhận transcript của worker

`data_quality_verifier`, `fit_verifier`, `report_verifier` đều không đọc lý lẽ/transcript của
node đứng trước nó, chỉ đọc dữ liệu có cấu trúc — nếu worker và verifier chung context thì
verifier chỉ gật gù với chính worker bằng font khác.
