# schema/job-requirement.md — Schema `JobRequirement`

Lớp **4 · Schema** của jobfit-graph. Trả lời: "node `extractor` phải trả về đúng những field
nào?" Một node trả văn xuôi tự do thay vì object đủ field này bị coi là vi phạm hợp đồng —
sửa lại, không đọc tiếp (nguyên tắc G2 mượn từ tài liệu tham chiếu).

## Field list đầy đủ

| Field | Bắt buộc? | Quy tắc |
|---|---|---|
| `title`, `company`, `domain` | Có | Trích nguyên văn |
| `skills_required[]`, `skills_nice[]` | Có (mảng rỗng nếu JD không nêu) | Không suy diễn thêm kỹ năng JD không viết |
| `years_exp` | Nếu JD ghi | |
| `location` | Có | Tên thành phố/tỉnh — dùng để tính `location_in_scope`, xem `docs/location-taxonomy.md` |
| `full_address` | Chỉ nếu JD ghi địa chỉ chi tiết (số nhà, đường, quận) | Để trống nếu JD chỉ ghi tên thành phố — đừng tự thêm chi tiết không có thật |
| `salary`, `work_mode` | Nếu JD ghi | |
| `jd_url` | Có | |
| `posted_date` | Có (nếu JD ghi) | Ngày đăng tin |
| `deadline_date` | Chỉ nếu JD ghi rõ | Hạn nộp hồ sơ — ưu tiên `YYYY-MM-DD`; căn cứ để loại tin hết hạn |
| `listing_status_raw` | Chỉ nếu trang tự hiện nhãn ("hết hạn"/"còn tuyển"...) | Chép nguyên nhãn, không diễn giải |
| `jd_text` | Có | Giữ nguyên đoạn mô tả yêu cầu — dùng để tính `content_hash` và làm evidence cho `fit_comparator`, đừng chỉ tóm tắt rồi vứt bản gốc |
| `content_hash` | Có (code tính) | Băm trên `jd_text` đã trích & chuẩn hoá — xem `reducers/README.md` |

## Field suy ra ở bước sau (không phải `extractor`)

| Field | Node tính | Định nghĩa ở |
|---|---|---|
| `fetch_status` (`ok`/`partial`/`blocked_by_site`/`stale_cache`) | `source_worker` | `failure_policies/per-node.md` |
| `retrieved_at` (mốc `retrieved_at` công cụ fetch báo về, rỗng nếu không báo) | `source_worker` | `failure_policies/per-node.md` §2b |
| status `present`/`vague`/`stale`/`absent` mỗi field quan trọng | `data_quality_verifier` | `failure_policies/per-node.md` |
| `expired_suspect` (`true`/`false`/`null`) | `data_quality_verifier` | `failure_policies/per-node.md` §2 |
| `location_in_scope` (`true`/`false`/`null`) | `data_quality_verifier` | `docs/location-taxonomy.md` |

## Hai mốc thời gian — không gộp chung

`posted_date` và `deadline_date` là hai field tách biệt, không phải một ô "Ngày" duy nhất —
xem `verifiers/README.md` check #9. (`application_start_date` đã bỏ khỏi schema và báo cáo
ngày 28/10/2026 theo yêu cầu người dùng.)
