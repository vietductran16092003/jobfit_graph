# graph-spec.md — jobfit-graph v2.0

Nguồn sự thật kiến trúc duy nhất của project **jobfit-graph**. File này chỉ giữ **phần đặc tả
cốt lõi**: bài toán giải quyết gì, domain/nguồn/phạm vi địa lý, vì sao dùng graph, và node
contract. Mọi chi tiết khác (rubric chấm điểm, schema dữ liệu, ràng buộc cứng, reduce bằng
code, verify, chịu lỗi, quan sát được, dữ liệu theo lần chạy, nơi thi hành luật máy) đã tách
sang các file riêng theo 11 lớp — xem bản đồ cấu trúc ở §0.

`SKILL.md` là nơi thi hành; hai tài liệu `docs/JF-KT-01...docx` (kiến trúc) và
`docs/JF-HD-01...docx` (hướng dẫn sử dụng) chỉ diễn giải lại các file đặc tả cho người đọc —
nếu có mâu thuẫn, các file trong lớp tương ứng đúng.

Thiết kế phỏng theo triết lý Map-Reduce-Verify → Gate → Fan-out-Verify và cách phân lớp 11
tầng của project `system-audit` nội bộ (tài liệu tham chiếu SA-KT-01 v2.1 / SA-HD-01 v3.1),
áp dụng cho bài toán khác: không đánh giá hệ thống bằng hồ sơ tài liệu, mà đánh giá **mức độ
phù hợp giữa tin tuyển dụng và kinh nghiệm cá nhân** dựa trên bằng chứng.

---

## 0. Bản đồ cấu trúc — 11 lớp

Mỗi lớp tồn tại để trả lời đúng một câu hỏi. Không lớp nào là trang trí — "nếu bỏ lớp này thì
hỏng ở đâu" là bài kiểm tra cho mỗi hàng dưới đây.

| Lớp | File | Trả lời câu hỏi gì | Bỏ đi thì hỏng ở đâu |
|---|---|---|---|
| 1 · Đặc tả | `graph-spec.md` (file này) | Hệ nên trông thế nào? Domain/nguồn/node nào? | Không ai biết graph đúng là gì |
| 2 · Phương pháp luận | `docs/location-taxonomy.md`, `docs/skill-taxonomy.yml` | Chấm `location_in_scope` theo tiêu chuẩn nào? Tên kỹ năng nào là một, thuộc nhóm nào khi gộp báo cáo? | Mỗi lần chạy lọc địa lý một kiểu; cùng một kỹ năng hiện thành nhiều dòng rời rạc |
| 3 · Rubric | `rubric/fit-rubric.md` | Chấm độ phù hợp, xếp ưu tiên, sinh lời khuyên/đánh giá theo công thức nào? | Excel mỗi lần một cách chấm, không so sánh được |
| 4 · Schema | `schema/job-requirement.md`, `schema/fit-assessment.md`, `schema/run-state.md` | Node trả về đúng field gì? State ghi ở đâu, tuổi thọ bao lâu? | Node trả văn xuôi tự do, verifier không kiểm được bằng máy |
| 5 · Ràng buộc cứng | `constraints/frozen-rules.md`, `constraints/budget.yml` | Cái gì tuyệt đối không được làm? Trần token bao nhiêu? | Claude lách luật khi có lý do nghe hợp lý |
| 6 · Reduce bằng code | `reducers/README.md` (+ `scripts/reducer.py`, `scripts/export_excel.py`, `scripts/cv_ingest.py`) | Việc gì code làm thay model? | Model tự đếm số liệu quyết định độ tin cậy của chính nó |
| 7 · Verify + cổng người | `verifiers/README.md`, `human_gates/README.md` | Ai kiểm bằng gì? Ai được duyệt & publish? | Không ai loại đầu ra sai trước khi vào báo cáo; Claude tự publish |
| 8 · Chịu lỗi | `failure_policies/per-node.md` | Node thiếu dữ liệu thì sao? | Báo cáo trông đầy đủ trong khi thiếu một phần |
| 9 · Quan sát được | `observability/metrics.md` | Hệ chạy khoẻ không? | Chỉ biết chạy xong, không biết chạy tốt tới đâu |
| 10 · Dữ liệu theo lần chạy | `runs/README.md` | Kết quả lần chạy nào nằm ở đâu, khi nào bị dọn? | Kết quả cũ trộn lẫn kết quả mới không kiểm soát |
| 11 · Nơi thi hành luật máy | `tools/README.md` | "Kiểm được bằng máy" là bằng máy nào — cái gì vẫn là phán đoán model? | Tick vào một luật không có code đứng sau thành lời khẳng định quá tay |

Ngoài 11 lớp: `assets/*.template.yml` (mẫu `profile.yml`/`confirmations.yml` cho người dùng
điền), `scripts/` (code của lớp 6), `docs/JF-KT-01*.docx` + `docs/JF-HD-01*.docx` (tài liệu
đọc thêm diễn giải lại các lớp trên, không phải nguồn sự thật).

---

## 1. Project giải quyết việc gì

Năm domain nghề nghiệp cố định: `devops` · `devsecops` · `it_support` · `it_helpdesk` · `ux_ui`.
Sáu nguồn tin cố định: `itviec` · `linkedin` · `topcv` · `social` (nhóm/forum công khai) ·
`indeed` · `vietnamworks`.
Phạm vi địa lý cố định: chỉ giữ tin có địa điểm ở **Hà Nội**, **Đà Nẵng**, hoặc trong bán kính
ước lượng **~100km** quanh một trong hai thành phố này — cách chấm chi tiết ở
`docs/location-taxonomy.md`. Tin ghi rõ `work_mode = remote` (toàn quốc) vẫn giữ bất kể địa
điểm công ty đăng ký ở đâu.

Đổi domain hoặc nguồn → sửa `domain-scope` ở §2 bên dưới. Đổi phạm vi địa lý → sửa
`docs/location-taxonomy.md`. Đừng sửa node.

Hai câu hỏi tách bạch, không trộn:

| | Câu hỏi 1 · Phase 1 | Câu hỏi 2 · Phase 2 |
|---|---|---|
| Hỏi gì | Tin tuyển dụng nào đang có cho 5 domain, trong phạm vi địa lý đã định, và JD có đủ thông tin đáng tin để đọc yêu cầu không? | Với kinh nghiệm đã có (do bạn tự khai trong `profile.yml`), mức độ phù hợp với từng tin là bao nhiêu, và nên ưu tiên gì? |
| Ra | `JobRequirement[]` đã trích xuất + trạng thái đầy đủ/tin cậy từng JD (`schema/job-requirement.md`) | `FitAssessment[]` theo 3 trục + `match_confidence` + `opportunity_score` + xếp hạng (`schema/fit-assessment.md`, `rubric/fit-rubric.md`) |

**Đợt (loop) là câu hỏi thứ ba, cấp hạ tầng, không phải nhu cầu nghiệp vụ:** "Đợt cào tiếp
theo có mở rộng được phạm vi tin mà không phải đọc lại tin cũ không?" Ba đợt trong một lần
chạy là vòng lặp giá trị nhất của hệ thống — xem `runs/README.md`.

## 2. Domain scope (đổi ở đây, không đổi ở node)

```yaml
domains: [devops, devsecops, it_support, it_helpdesk, ux_ui]
sources:
  itviec:       { type: search_site, fetch: web }
  linkedin:     { type: search_site, fetch: web, note: "hay chặn bot — xem failure_policies/per-node.md" }
  topcv:        { type: search_site, fetch: web }
  social:       { type: mixed,       fetch: web, note: "nhóm/forum công khai, không group riêng tư" }
  indeed:       { type: search_site, fetch: web, note: "site:vn.indeed.com" }
  vietnamworks: { type: search_site, fetch: web, note: "site:vietnamworks.com" }
  careers:      { type: company_site, fetch: web, note: "MỚI 15/12/2026 — trang tuyển dụng của chính công ty; không quét mù, chỉ quét danh sách công ty đã có ở job-store (xem SKILL.md §2 'Nguồn careers')" }
keywords_by_domain:
  devops:      [DevOps Engineer, Site Reliability Engineer, Platform Engineer, CI/CD]
  devsecops:   [DevSecOps, Security Engineer + DevOps, Cloud Security Engineer]
  it_support:  [IT Support, Desktop Support, Technical Support Engineer]
  it_helpdesk: [IT Helpdesk, Service Desk, Helpdesk Technician]
  ux_ui:       [UX/UI Designer, Product Designer, UI Designer, UX Researcher]
```

Phạm vi địa lý (`location_scope`) không lặp lại ở đây — xem toàn bộ chi tiết phân loại ở
`docs/location-taxonomy.md` (lớp 2 · Phương pháp luận).

## 3. Vì sao graph fan-out, không phải một vòng lặp tuần tự

5 domain × 6 nguồn = tối đa 30 luồng thu thập độc lập tuyệt đối — không luồng nào cần biết
kết quả luồng khác trước khi chạy (điều kiện an toàn cho fan-out: dữ liệu cụ thể qua mỗi cạnh,
ghi cô lập theo domain+source, không tranh chấp API rate-limit chung). Đây không phải bounded
discovery loop (không có gì để "thăm dò" — 5 domain và 6 nguồn đã biết trước); dùng shape
Map-Reduce-Verify là đúng. `fan_out_width_phase1` (`constraints/budget.yml`) vẫn giới hạn số
luồng chạy song song trong một batch — 30 ô không có nghĩa mở 30 luồng cùng lúc, chỉ là tổng
số ô cần quét dần qua các batch/đợt.

## 4. Node contract (11 node, Nhận/Trả)

| Node | Phase | Nhận | Trả |
|---|---|---|---|
| `intake` | 1 | `domain_scope`, `location_scope`, `run_mode`, `run_id`, `profile.yml`, `doc-fingerprints.json` (chỉ nếu resume — xem `runs/README.md`), `cell-status.json` (chỉ nếu resume — xem `schema/run-state.md`) | `fetch_plan` (30 ô domain×source), `mode_effective`, `known_job_hashes`, reset `cell-status.json` = `pending` cho ô chưa `done`/`failed`-chờ-thử-lại |
| `source_worker` ×30 tối đa (fan-out theo domain×source) | 1 | `site_target`, `domain`, `keywords`, `known_job_hashes` | `JobPostingRaw[]`, `fetch_status`; tự ghi `cell-status.json` = `running` NGAY TRƯỚC khi bắt đầu, `done`/`failed` khi xong ô đó |
| `extractor` | 1 | `JobPostingRaw[]` | `JobRequirement[]` — schema đầy đủ ở `schema/job-requirement.md` |
| `data_quality_verifier` | 1 | `JobRequirement[]` | Trạng thái field + `expired_suspect` + `location_in_scope` — xem `failure_policies/per-node.md`, `docs/location-taxonomy.md` |
| `reducer` | 1→2 | `JobRequirement[]` mới, `job-store.json` (loop trước trong cùng lần chạy) | job store hợp nhất, 6 anchor + `jobs_excluded_by_location`, 3 metric tiến độ — xem `reducers/README.md`, `observability/metrics.md` |
| `cv_ingest` (chỉ khi người dùng gửi CV PDF) | 0 | CV PDF, `profile.yml` cũ | `profile.yml` mới `review_status: "chờ duyệt"` (bản cũ vào `runs/_archive/`), `cv_text.txt`; dừng ở cổng duyệt profile — xem `SKILL.md §0.2`, `scripts/cv_ingest.py` |
| `profile_loader` | song song | `profile.yml` (bắt buộc `review_status ≠ "chờ duyệt"`), `confirmations.yml` | `Profile` chuẩn hoá + `evidence_refs` |
| `fit_comparator` ×3 (fan-out theo trục) | 2 | `JobRequirement[]`, `Profile`, `evidence_refs` | `FitAssessment[]` theo trục — xem `schema/fit-assessment.md` |
| `fit_verifier` | 2 | `FitAssessment[]` từ cả 3 trục | route `pass`/`retry`/`ask_user` — xem `verifiers/README.md` |
| `evidence_gate` | — | completeness theo domain, `ers` theo trục | route `full`/`degraded`/`halt` riêng từng trục |
| `synthesis` | 2 | `FitAssessment` đã verify, 6 anchor, route_by_axis | `match_confidence`, `opportunity_score`, `advice`, `assessment` — xem `rubric/fit-rubric.md` |

`report_verifier` và `human_gate` không phải node dữ liệu — là cổng, xem `verifiers/README.md`
và `human_gates/README.md`.

## 5. Năm cạnh liên-run (cho phép loop 3 đợt không đọc lại, và resume không sót/trùng ô)

| Cạnh | Dữ liệu đi qua | Mất gì nếu bỏ |
|---|---|---|
| `doc-fingerprints.json` → `intake` | `content_hash` + trạng thái từng JD đã cào | Cào lại toàn bộ mỗi đợt, tốn token gấp 3 |
| `job-store.json` (loop trước) → `reducer` | `JobRequirement[]` đã trích, carry-forward | Không dedupe được, báo cáo trùng lặp |
| `anchors.json` (loop trước) → `reducer` | 6 anchor của loop trước | Không tính được 3 metric tiến độ |
| `confirmations.yml` → `profile_loader` | Câu trả lời bạn đã cho khi thiếu evidence | Hỏi lại câu đã trả lời — phiền bạn vô ích |
| `cell-status.json` → `intake` / `source_worker` (MỚI) | Trạng thái `pending/running/done/failed` từng ô domain×source của đợt hiện tại — xem `schema/run-state.md` | Không biết ô nào chạy dở khi resume — có thể bỏ sót ô (coi nhầm ô dở dang là done) hoặc chạy trùng ô (coi nhầm ô đã xong là chưa chạy) |

`confirmations.yml` là tài sản của **hồ sơ** (gắn với bạn, không gắn với một lần chạy cụ thể)
nên KHÔNG bị xoá khi dọn kết quả cũ — chỉ `job-store.json` và `runs/<run_id>/` cũ mới bị dọn,
xem `runs/README.md`.

---

*Nguồn tham chiếu triết lý kiến trúc và cách phân lớp: SA-KT-01 v2.1 / SA-HD-01 v3.1 (nội bộ
FPT Corporation, Khối System Operations — dùng làm hình mẫu thiết kế, không phải chuẩn áp dụng
trực tiếp). Đây là tài liệu cá nhân, không phải hệ thống nội bộ doanh nghiệp.*
