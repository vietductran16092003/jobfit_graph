# constraints/frozen-rules.md — Chín frozen rule

Lớp **5 · Ràng buộc cứng** của jobfit-graph. Khác rulebook thường ở chỗ: rulebook lớn dần theo
kinh nghiệm, frozen rule không đổi trừ khi bạn (chủ project) quyết định đổi. Claude không được
lách, kể cả khi có lý do nghe hợp lý.

| # | Luật | Chống chế độ hỏng nào |
|---|---|---|
| 1 | Không claim khớp kỹ năng/kinh nghiệm nếu thiếu `evidence_refs` trỏ tới `profile.yml`/`confirmations.yml` | Model tự suy diễn "chắc bạn cũng biết X" |
| 2 | Không trích dẫn JD chưa thực sự đọc được (`blocked`/`partial`) | Bịa yêu cầu công việc |
| 3 | Không quy đổi `match_confidence` ↔ `opportunity_score` | Trộn "đáng tin đến đâu" với "nên ưu tiên gì" |
| 4 | 6 anchor + 3 metric tiến độ luôn ở đầu mọi báo cáo | Báo cáo trông đầy đủ hơn dữ liệu thật |
| 5 | Chỉ bạn được duyệt & move báo cáo khỏi `outputs/pending/` | Tự publish kết luận chưa duyệt |
| 6 | Không tự mở rộng ngoài domain/nguồn/phạm vi địa lý đã định (`graph-spec.md §2`, `docs/location-taxonomy.md`) | Phạm vi trôi dần không kiểm soát |
| 7 | Bằng chứng "nghe nói/chưa xác nhận" không tính ngang bằng chứng đã xác nhận | Làm đẹp `match_confidence` giả |
| 8 | Không đề xuất học kỹ năng X khi chưa biết baseline hiện tại của bạn ở kỹ năng đó | Khuyên vô căn cứ |
| 9 | Cache (`content_hash`) không được lách bằng chứng — nội dung JD đổi thì phải đọc lại | Báo cáo cũ đội lốt báo cáo mới |

## Anti-pattern cấm tuyệt đối

- Sửa tay số liệu trong Excel cho khớp cái mình muốn thấy. Sửa dữ liệu nguồn (JD, profile.yml),
  đừng sửa output.
- Tăng phạm vi carry-forward để một lần chạy vừa khít ngân sách token — xem
  `constraints/budget.yml`.
- Đề xuất một cơ chế mới (vd domain/nguồn thứ N+1) mà không đi hết 9 dòng ở trên, từng dòng một.
- Nới rule #9 (cache) để tiết kiệm thêm token.

## Tạo profile.yml từ CV (28/10/2026) — không nới rule #1/#7

Claude được chép CV vào `profile.yml` (`SKILL.md §0.2`) nhưng: chỉ chép điều CV ghi, mỗi mục
kèm `CV: <trích nguyên văn>` được code kiểm có thật trong CV, và profile ở trạng thái
`"chờ duyệt"` không được dùng làm bằng chứng cho tới khi bạn duyệt. Nhờ vậy `evidence_refs` vẫn
luôn trỏ tới thứ bạn đã xác nhận — rule #1 và #7 giữ nguyên, không có ngoại lệ.

## Việc dọn kết quả cũ mỗi lần chạy mới (xem `runs/README.md`) mở rộng rule #5

Rule #5 gốc chỉ nói "chỉ bạn được duyệt & move báo cáo". Từ 04/09/2026, hành động **dọn/archive
kết quả lần chạy trước** cũng là một quyết định thuộc về bạn theo tinh thần rule này: hệ thống
làm việc dọn dẹp đó tự động theo mặc định mới, nhưng luôn phải nói rõ đã làm gì (không âm thầm),
và bạn luôn có thể yêu cầu resume/không dọn — chi tiết ở `runs/README.md`.
