# tools/README.md — Nơi thi hành luật máy

Lớp **11 · Nơi thi hành luật máy** của jobfit-graph (mượn bài học từ SA-KT-01 §15: "luật phải
kiểm được bằng script, không chỉ viết ra"). Ở quy mô công cụ cá nhân này, jobfit-graph không có
bộ test tự động 113 ca như tài liệu tham chiếu — nhưng vẫn cần khai rõ **ranh giới cái gì có
code đứng sau, cái gì chỉ còn là phán đoán ngữ nghĩa của Claude**, để không lặp lại bài học
"cụm chữ kiểm được bằng máy xuất hiện mà không có dòng code nào đứng sau".

## Luật nào đã có code thi hành (`scripts/reducer.py`, `scripts/export_excel.py`)

| Luật/nhãn | Đặc tả ở | Thi hành ở |
|---|---|---|
| Dedupe theo `content_hash` | `schema/job-requirement.md` | `scripts/reducer.py:content_hash`, `cmd_phase1` |
| 6 anchor + `jobs_excluded_by_location` | `observability/metrics.md` | `scripts/reducer.py:cmd_phase1`, `cmd_phase2` |
| 3 metric tiến độ loop | `observability/metrics.md` | `scripts/reducer.py:cmd_phase1` |
| Nhãn Độ tin cậy (Cao/Vừa/Thấp/Không rõ) | `rubric/fit-rubric.md §1` | `scripts/export_excel.py:conf_label` |
| Nhãn Mức ưu tiên (gain×effort) | `rubric/fit-rubric.md §1` | `scripts/export_excel.py:priority_tier_for` |
| Câu `advice` | `rubric/fit-rubric.md §2` | `scripts/export_excel.py:advice_for` |
| Câu `assessment` | `rubric/fit-rubric.md §3` | `scripts/export_excel.py:assessment_for` |
| Lọc `location_in_scope = false` khỏi bảng chính | `docs/location-taxonomy.md` | `scripts/export_excel.py:build` (biến `in_scope_jobs`) |

## Việc vẫn ở tầng model — code KHÔNG làm được, và vì sao

| Việc | Vì sao code không làm được |
|---|---|
| Tính `location_in_scope` khi địa điểm không nằm sẵn trong danh sách tỉnh lân cận | Cần hiểu biết địa lý thông thường để ước lượng khoảng cách — không phải tra bảng thuần tuý |
| Gán `present`/`vague`/`stale`/`absent` cho một field JD | Cần đọc hiểu ngữ nghĩa câu JD viết, không chỉ kiểm tra field có rỗng hay không |
| Xác định `expired_suspect` từ `listing_status_raw` | Cần đọc hiểu nhãn trang web viết (không phải danh sách cố định các chuỗi) |
| So khớp `skills_required` của JD với `tools_used` trong `profile.yml` (`fit_comparator`) | Cần hiểu "cùng công cụ" dù tên gọi khác nhau (vd "K8s" và "Kubernetes") |
| Quyết định site có `fetch_status = blocked_by_site` hay không | Cần đọc phản hồi trang web (captcha, trang đăng nhập...) |

## Nguyên tắc chung

Ở mọi chỗ một con số hoặc nhãn quyết định điều gì đó cho người dùng (độ tin cậy, mức ưu tiên,
có nằm trong phạm vi địa lý không), hỏi: **con số này do ai sinh ra?** Nếu do model, tìm cách
đẩy sang code hoặc một bảng quy đổi cố định (như đã làm ở bảng thứ nhất). Nếu không thể (bảng
thứ hai), khai rõ ràng đây là phán đoán ngữ nghĩa, đừng ngụy trang nó thành "kiểm được bằng
máy".
