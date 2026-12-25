# failure_policies/per-node.md — Chịu lỗi (Degrade visibly)

Lớp **8 · Chịu lỗi** của jobfit-graph. Không giấu việc thiếu — khi một node không lấy được đủ
dữ liệu, nó nói rõ ra thay vì đoán hoặc lách.

## 1. Bảng degrade chính

| Tình huống | Hành vi | Vì sao |
|---|---|---|
| Site chặn bot / captcha / cần đăng nhập | `fetch_status = blocked_by_site`, ghi rõ trong log, KHÔNG cố lách chặn | Tôn trọng điều khoản dịch vụ của trang; JD không đọc được thì không được xuất hiện trong báo cáo Excel |
| JD tồn tại nhưng thiếu field quan trọng (`skills_required` vắng) | `data_quality_verifier` gán `absent`, `evidence_gate` hạ trục đó xuống `degraded` cho JD đó | Không đoán yêu cầu công việc |
| CV PDF dạng ảnh (`cv_ingest.py extract` báo `scanned_suspect`) | OCR theo skill `pdf`/`pdf-reading`; OCR vẫn không đọc được → dừng, báo người dùng, giữ nguyên `profile.yml` cũ (chưa archive) | Không đoán nội dung CV |
| PDF gửi kèm không phải CV (hợp đồng, hoá đơn...) | Hỏi người dùng trước khi archive profile cũ | Tránh thay hồ sơ thật bằng file nhầm |
| `cv_ingest.py check` báo trích dẫn không có trong CV | Sửa cho đúng nguyên văn hoặc bỏ mục đó, chạy lại check tới khi `ok` | Frozen rule #1 — không bịa bằng chứng |
| `profile.yml` có `review_status: "chờ duyệt"` | Không chấm điểm; hỏi người dùng duyệt (vắng mặt → dừng) | Bằng chứng chưa xác nhận — frozen rule #7 |
| `profile.yml` thiếu field trục nào đó cần | `fit_comparator` route `ask_user` qua `human_gates/README.md`, không tự suy diễn | Frozen rule #1 |
| Toàn bộ một domain×source `blocked_by_site` 3 đợt liền | Ghi vào "Việc chưa xong" của báo cáo, không lặp lại cố thử | Tránh tốn token vô ích |
| JD không ghi rõ địa điểm, hoặc địa điểm không đủ cụ thể để ước lượng khoảng cách | `location_in_scope = null`, vẫn hiện trong bảng chính kèm nhãn "Chưa rõ vị trí" | Không tự loại bỏ một tin chỉ vì thiếu dữ liệu địa lý — xem `docs/location-taxonomy.md` |
| JD không ghi `deadline_date` | Để trống ô Hạn nộp, `expired_suspect = null`, tin **vẫn giữ** trong báo cáo với nhãn "Không ghi hạn" | Không ghi hạn ≠ hết hạn — đừng loại tin chỉ vì thiếu dữ liệu |

## 2. `expired_suspect` — tin có vẻ đã hết hạn

Ba nguồn bằng chứng, ưu tiên theo thứ tự, KHÔNG suy diễn khi cả ba đều thiếu:

| Có bằng chứng gì | `expired_suspect` |
|---|---|
| Trang hiện rõ nhãn "hết hạn"/"đã đóng"/"ngừng tuyển"/"closed"/"expired" (`listing_status_raw`) | `true` |
| Có `deadline_date` cụ thể và đã qua ngày chạy (`run_date > deadline_date`) | `true` |
| Có `deadline_date` cụ thể và chưa qua, hoặc trang hiện rõ "còn tuyển"/"đang tuyển" | `false` |
| Không có `listing_status_raw`, không có `deadline_date` | `null` (không rõ — KHÔNG suy ra từ `posted_date` một mình) |

`stale` (JD đăng quá lâu — gán bởi `data_quality_verifier`) và `expired_suspect` (tin có vẻ đã
đóng) là hai việc khác nhau — một tin `stale` vẫn có thể đang tuyển thật, và một tin mới đăng
vẫn có thể đã đóng sớm vì tuyển đủ. Không dùng `stale` làm proxy cho `expired_suspect`; giữ
`null` nếu không có bằng chứng trực tiếp, đừng đoán theo tuổi tin.

## 2b. `stale_cache` — trang chỉ trả về bản lưu cũ (MỚI 15/12/2026)

Sự cố thật ở run `2026-12-14-r01`: Indeed vẫn liệt kê tin trong trang tìm kiếm, nhưng trang chi
tiết trả về **bản lưu từ 17/10 và 20/10/2026**. `source_worker` ghi `fetch_status = ok`, nên hai
tin đã đóng vào bảng với độ tin cậy 88% — đúng nhóm được khuyên apply trước. Kiểm lại ngày hôm
sau: trang gốc của công ty báo tin không còn.

Quy tắc bắt buộc:

1. Mỗi lần `WebFetch` (hoặc công cụ trình duyệt) trả về mốc thời gian lấy trang — thường ở dạng
   ghi chú `retrieved_at: <ngày> (stored copy)` — chép nguyên mốc đó vào field `retrieved_at`
   của `JobRequirement`. Không có mốc thì để rỗng.
2. Nếu `retrieved_at` cũ hơn ngày chạy quá `stale_cache_max_age_days`
   (`constraints/budget.yml`, mặc định 30 ngày): ghi `fetch_status = "stale_cache"`.
3. Tin `stale_cache` **không vào bảng xếp hạng chính** (`scripts/export_excel.py` tự lọc, đếm
   vào `jobs_excluded_unreadable`) — giống `partial`/`blocked_by_site`, theo
   `verifiers/README.md` check #2.
4. `stale_cache` **không** tự làm `expired_suspect = true`. Bản lưu cũ nói lên "không biết tin
   còn sống không", không phải "tin đã chết" — giữ `expired_suspect = null` trừ khi có bằng
   chứng theo bảng §2.
5. Cách gỡ: xác minh lại trên **trang tuyển dụng của chính công ty** (nguồn `careers`, xem
   `graph-spec.md §2`). Trang công ty báo tin không còn/không xem được → `expired_suspect = true`,
   chép bằng chứng vào `listing_status_raw`. Trang công ty còn JD và còn cách nộp →
   `fetch_status = ok` với `jd_url` trỏ về trang công ty.

Không được "chữa" tin `stale_cache` bằng cách fetch lại chính URL đó rồi hy vọng cache mới hơn —
cùng một bản lưu sẽ trả về như cũ.

## 3. LinkedIn — trường hợp degrade thường gặp nhất

LinkedIn thường chặn crawl trực tiếp mạnh nhất — ưu tiên dùng kết quả tìm kiếm công khai
(snippet từ WebSearch) làm JD tối thiểu nếu không mở được trang đầy đủ; đánh dấu
`fetch_status = partial` và ghi rõ trong báo cáo là dữ liệu chưa đầy đủ, đừng suy diễn phần
còn thiếu.
