# observability/metrics.md — Quan sát được

Lớp **9 · Quan sát được** của jobfit-graph. Trả lời: "hệ chạy khoẻ không?" Sáu anchor + 3
metric tiến độ loop, đếm bằng code (`scripts/reducer.py`, xem `reducers/README.md`) — model
không được tự ước lượng các con số này, chỉ đọc kết quả script in ra.

## 6 anchor

| Anchor | Công thức | Trả lời |
|---|---|---|
| `Jobs_Found` | Tổng số tin tìm thấy (cộng dồn qua các đợt) | Có bao nhiêu tin? |
| `Jobs_Readable` | Số tin `fetch_status = ok` | Đọc được đủ bao nhiêu? |
| `JD_Completeness` (%) | % field quan trọng có đủ thông tin | Tin đọc được có nói đủ không? |
| `Evidence_Readiness` (%) | % `FitAssessment` có bằng chứng, không phải suy diễn | Đánh giá phù hợp có căn cứ không? |
| `Fit_Coverage` | Số tin đã chấm đủ cả 3 trục / tổng tin đọc được | Chấm được bao nhiêu tin? |
| `jobs_excluded_by_location` | Số job `location_in_scope = false` (MỚI) | Đã lọc bớt bao nhiêu ngoài phạm vi địa lý? |

## 3 metric tiến độ loop (chỉ có nghĩa từ đợt 2)

```
jobs_new            = số JD content_hash chưa từng thấy ở loop trước
jobs_carried        = số JD carry-forward, không đọc lại → token tiết kiệm
read_coverage_delta = jobs_new / (jobs_new + jobs_carried)   # đợt này mở rộng bao nhiêu
```

Không có nơi lưu số liệu đợt trước thì công thức không có dữ liệu — code trả `null`, đừng đọc
`0`. "Chưa có gì để so" và "so rồi, không đổi" là hai tình huống khác nhau.

## Format ghi ra đĩa

`anchors_loop<n>.json` trong `runs/<run_id>/` (xem `schema/run-state.md`), ghi bởi
`scripts/reducer.py`. In nguyên JSON script trả về làm dòng tiến độ trong task list — không tự
tính lại các con số này bằng tay.

## Frozen rule liên quan

6 anchor + 3 metric tiến độ **luôn ở đầu mọi báo cáo** (frozen rule #4, xem
`constraints/frozen-rules.md`) — báo cáo trông đầy đủ hơn dữ liệu thật đằng sau nó là chế độ
hỏng mà anchor tồn tại để ngăn.
