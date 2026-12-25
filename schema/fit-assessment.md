# schema/fit-assessment.md — Schema `FitAssessment`

Lớp **4 · Schema**. Trả lời: "node `fit_comparator` (×3 trục) phải trả về đúng những field
nào?" Công thức chấm điểm nằm ở `rubric/fit-rubric.md`; file này chỉ định nghĩa hình dạng dữ
liệu.

## Ba trục, chạy song song, không đọc kết quả của nhau

| Trục | So gì | Field trả về |
|---|---|---|
| `skills_axis` | `skills_required[]`/`skills_nice[]` của JD với `tools_used` trong `profile.yml` | `matched[]`, `missing[]` |
| `experience_axis` | `years_exp` JD với `years` theo domain trong `profile.yml`, cộng `certifications` | `matched[]`, `missing[]` |
| `context_axis` | `location`/`work_mode`/`salary` JD với `preferences` trong `profile.yml` | `matched[]`, `missing[]` |

Mỗi phần tử trong `matched[]` **bắt buộc** kèm `evidence_refs` trỏ đúng vị trí trong
`profile.yml`/`confirmations.yml` (vd `profile.yml#experience[0].tools_used[1]`) — không có
`evidence_refs` thì không được coi là `matched`, xem `verifiers/README.md` (`fit_verifier`
chặn claim này).

Nếu JD yêu cầu một điều kiện mà `profile.yml` không nhắc tới và cũng chưa có trong
`confirmations.yml`, phân loại theo **loại điều kiện** (SỬA 15/12/2026 — luật cũ xếp tất cả vào
`route: ask_user`, khiến `skills_missing` gần như luôn rỗng và cột `advice` luôn báo "Khớp tốt"
dù hồ sơ thiếu nửa yêu cầu; đó là lỗi thiết kế, không phải sự thận trọng):

| Loại điều kiện | Route | Vì sao |
|---|---|---|
| **Kỹ năng / công cụ / bằng cấp / chứng chỉ** — thứ một CV đầy đủ sẽ liệt kê nếu có | `missing` với `reason: "not_evidenced"`, hiển thị là **"chưa thể hiện trong hồ sơ"** | Vắng mặt trong một CV hoàn chỉnh là bằng chứng yếu nhưng có thật. Báo cáo này chấm **độ phù hợp của hồ sơ**, không phán xét người dùng biết gì — nên "chưa thể hiện" là kết luận đúng, còn im lặng bỏ qua là sai. Frozen rule #7 vẫn giữ: `missing` loại này KHÔNG được mô tả là "bạn không biết X". |
| **Mong muốn cá nhân** — lương, hình thức làm việc, cấp bậc nhắm tới, nơi ở | `route: ask_user` | `profile.yml#preferences` để trống là thiếu dữ liệu thật, không suy ra được từ CV. |
| **Điều kiện mơ hồ** — "kinh nghiệm làm việc", "chịu được áp lực", "có trách nhiệm" | `route: ask_user` | Không đo được, xếp vào `missing` sẽ làm nhiễu `effort`. |
| **Domain mà `profile.yml` không có khối nào** (vd JD `ux_ui` khi profile không có `domain: ux_ui`) | cả trục `route: ask_user` | Không phải "thiếu kỹ năng" mà là "chưa có dữ liệu để so" — xem `evidence_gate`. |

Mọi mục `missing` với `reason: "not_evidenced"` **đồng thời** phải vào `pending_questions`
(gộp theo kỹ năng, không lặp theo từng tin) để người dùng xác nhận — câu trả lời ghi vào
`confirmations.yml` sẽ đổi mục đó thành `matched` ở lượt sau. Mục `route: ask_user` chỉ vào
`pending_questions`, không tính vào `matched` lẫn `missing`.

## Field tổng hợp (do `synthesis` gắn sau khi cả 3 trục xong)

| Field | Định nghĩa ở |
|---|---|
| `match_confidence` | `rubric/fit-rubric.md` §1 |
| `opportunity_score` | `rubric/fit-rubric.md` §1 |
| `advice` | `rubric/fit-rubric.md` §2 |
| `assessment` | `rubric/fit-rubric.md` §3 |

## Route riêng từng trục

`evidence_gate` route `full`/`degraded`/`halt` **riêng từng trục** dựa trên tỷ lệ JD có đủ dữ
liệu để chấm trục đó (ngưỡng: ≥80% full, 50–79% degraded, <50% halt cho trục đó — JD vẫn hiện
trong báo cáo nhưng trục đó ghi rõ "chưa đủ căn cứ"). Không chặn cứng toàn hệ — xem
`verifiers/README.md`.
