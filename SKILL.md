---
name: "jobfit-graph"
description: "Cào tin tuyển dụng DevOps, DevSecOps, IT Support, IT Helpdesk, UX/UI từ ITviec, LinkedIn, TopCV, Indeed, VietnamWorks và trang tuyển dụng của chính công ty (careers) — chỉ giữ tin ở Hà Nội, Đà Nẵng hoặc ~100km quanh hai thành phố này (hoặc remote) — so với hồ sơ kinh nghiệm cá nhân (profile.yml) để chấm phù hợp (nhãn Cao/Vừa/Thấp), đưa ra đánh giá + lời khuyên, xuất Excel (tên file = từ khoá + ngày quét) có địa chỉ, ngày đăng, hạn nộp — bảng chính CHỈ gồm tin còn hạn nộp hồ sơ; tin không ghi hạn tách sang sheet "Chưa rõ hạn". LUÔN dùng khi người dùng nói tới: tìm việc, đánh giá độ phù hợp JD, so CV với tin tuyển dụng, quét thị trường IT/UX-UI, hoặc nhắc \"jobfit-graph\". Mỗi lần gọi là MỘT LƯỢT MỚI — job-store cũ bị dọn trước khi quét, trừ khi xin resume/cộng dồn. Chạy theo graph-spec.md; LUÔN dùng task list (TaskCreate/TaskUpdate) hiện tiến độ; LUÔN đọc file lớp tương ứng (graph-spec.md §0 \"Bản đồ cấu trúc\") khi cần chi tiết thay vì đoán; KHÔNG BAO GIỜ tự suy diễn kinh nghiệm người dùng — chỉ dùng profile.yml/confirmations.yml.\n"
---

# jobfit-graph — cào tin tuyển dụng & chấm độ phù hợp

Project được tổ chức thành **11 lớp file**, phỏng theo cách phân lớp của `SA-KT-01`
(xem `docs/JF-KT-01-kien-truc-va-ky-thuat.docx`). `graph-spec.md` chỉ còn giữ phần đặc tả cốt
lõi (bài toán, domain/nguồn, node contract) và một **bản đồ cấu trúc ở §0** trỏ sang từng file
lớp — luôn bắt đầu từ đó khi cần tìm chi tiết. File này (`SKILL.md`) là nơi thi hành từng
bước; nếu nội dung ở đây lệch với file lớp tương ứng, làm theo file lớp và báo cho người dùng
biết.

Hai tài liệu đọc thêm cho người dùng (không cần đọc lại khi thi hành, chỉ tham chiếu khi họ
hỏi "vì sao thiết kế thế này"): `docs/JF-KT-01-kien-truc-va-ky-thuat.docx`,
`docs/JF-HD-01-huong-dan-su-dung.docx`.

## 0. Trước khi chạy lần đầu — bắt buộc dừng nếu thiếu

1. **Người dùng có gửi kèm file CV dạng PDF trong lượt gọi này không?**
   - **Có** → làm theo §0.2 (tạo `profile.yml` mới từ CV, lưu bản cũ vào `_archive`, **dừng chờ
     người dùng duyệt** rồi mới đi tiếp). Chỉ tính PDF người dùng đính kèm *ở lượt này* — một CV
     cũ nằm sẵn trong thư mục không phải là yêu cầu tạo lại profile.
   - **Không** → dùng `profile.yml` hiện có, như trước. Kiểm tra file đã tồn tại và đã được điền
     chưa (không phải bản mẫu còn nguyên ví dụ), và `review_status` không phải `"chờ duyệt"`
     (nếu còn chờ duyệt — tức lần trước tạo từ CV mà người dùng chưa duyệt — hỏi họ duyệt trước).
     Nếu chưa có file: copy `assets/profile.template.yml` ra vị trí làm việc, đưa cho người
     dùng, và **DỪNG LẠI CHỜ HỌ ĐIỀN** (hoặc gửi CV PDF để Claude chép giúp theo §0.2) — đây là
     quyết định kiến trúc, không phải lịch sự. Node `fit_comparator` không có gì để so khớp nếu
     không có file này. Ngoài luồng CV ở §0.2, Claude **không được tự viết nội dung profile.yml
     thay người dùng**, kể cả khi họ mô tả kinh nghiệm bằng lời trong chat — hãy chép đúng lời
     họ nói vào file rồi nhờ họ xác nhận, đừng diễn giải thêm. Nếu `profile.yml` đã có nhưng còn
     thiếu khối `domain: ux_ui`, báo cho người dùng và hỏi họ có muốn điền thêm domain này
     không trước khi quét (đừng tự thêm nội dung hộ họ).
2. Xác định `run_id` dạng `<YYYY-MM-DD>-r<nn>` (số thứ tự tăng nếu chạy nhiều lần trong ngày).
   Đồng thời ghi lại `search_keyword` = cụm từ khoá người dùng gõ khi gọi skill (vd "devops hà
   nội", "ux ui đà nẵng") — giữ nguyên lời họ, không diễn giải — và `scan_date` = ngày quét. Hai
   giá trị này dùng để đặt tên file Excel ở §4. Người dùng không gõ từ khoá nào (chỉ "chạy
   jobfit-graph") thì để `search_keyword` rỗng; script tự lấy tên domain đã quét thay thế.
3. **Hỏi: đây là lượt tìm MỚI hay resume một lần chạy bị ngắt?** Mặc định là lượt mới —
   xem §0.5 ngay dưới đây để dọn kết quả cũ trước khi tiếp tục (chi tiết đầy đủ ở
   `runs/README.md`). Chỉ bỏ qua §0.5 nếu người dùng xác nhận muốn resume đúng `run_id` cũ
   hoặc muốn cộng dồn (`incremental`). Nếu resume: đọc `runs/<run_id>/cell-status.json`
   trước khi giao lại việc cho `source_worker` — ô `done` thì bỏ qua, ô `running` (bị ngắt
   giữa chừng) bắt buộc chạy lại từ đầu, xem quy tắc đầy đủ ở `schema/run-state.md` và
   `runs/README.md` mục "Resume cấp ô".
4. Hỏi hoặc suy ra domain scope thực tế cần quét — mặc định cả 5 domain trong
   `graph-spec.md §2` (kể cả `ux_ui`); nếu người dùng chỉ muốn 1-2 domain, dùng chế độ
   `targeted`.
5. Xác nhận phạm vi địa lý (mặc định: Hà Nội, Đà Nẵng, hoặc bán kính ~100km quanh hai thành
   phố này, cộng với tin remote toàn quốc — xem `docs/location-taxonomy.md`). Nếu người dùng
   muốn đổi phạm vi địa lý, sửa ở `docs/location-taxonomy.md` trước, đừng lọc tay ở bước sau.
6. Xác định `run_mode`: mặc định **`full` cho mọi lượt mới** (vì đã dọn sạch ở §0.5);
   `incremental` CHỈ khi người dùng chủ động xin cộng dồn/resume; `targeted` nếu người dùng
   giới hạn phạm vi. Nếu hệ thống tự ép về `full` vì lý do khác (đổi domain/location scope...),
   **phải nói rõ lý do** — im lặng ép `full` là lỗi thi hành (`constraints/budget.yml`).

## 0.2. Tạo `profile.yml` từ CV PDF (chỉ khi người dùng gửi CV ở lượt này — thêm 28/10/2026)

Người dùng muốn gửi CV thay vì tự điền profile. Đây là **ngoại lệ có kiểm soát** của luật "Claude
không viết profile thay người dùng": Claude chỉ được **chép** điều CV ghi, mọi mục đều kèm trích
dẫn nguyên văn từ CV, code kiểm trích dẫn có thật, và người dùng duyệt trước khi file được dùng
làm bằng chứng (frozen rule #1, #7 vẫn giữ nguyên). Làm đúng thứ tự:

1. **Trích text** — `python3 scripts/cv_ingest.py extract --cv <file.pdf> --out runs/state/cv_text.txt`.
   Nếu `scanned_suspect = true` (CV dạng ảnh), OCR theo skill `pdf`/`pdf-reading` rồi ghi kết quả
   vào cùng `cv_text.txt`. Không đọc được thì dừng, báo người dùng — **đừng** đoán nội dung CV.
2. **Lưu bản cũ** — `python3 scripts/cv_ingest.py archive --profile profile.yml --archive-dir runs/_archive`
   (chuyển, không xoá; script tự đặt tên `profile-<ngày>.yml`). **Không đụng** `confirmations.yml`
   — câu trả lời đã xác nhận vẫn đúng với người dùng dù CV đổi.
3. **Chép vào khuôn** `assets/profile.template.yml`, giữ đúng cấu trúc và tên field:
   - Đầu file: `source: "cv:<tên file CV>"`, `review_status: "chờ duyệt"`, `updated: <hôm nay>`.
     `owner` lấy tên trên CV nếu có.
   - Mỗi `tools_used[]`: `name` = tên kỹ năng/công cụ **CV có ghi**; `evidence` = `"CV: <trích
     nguyên văn câu/cụm trong CV nhắc tới nó>"` (nhiều đoạn thì nối bằng ` … `); `proficiency`
     để `""` trừ khi CV ghi rõ mức độ (đừng suy ra "thành thạo" từ số năm).
   - `years` theo domain: chỉ điền nếu CV có mốc thời gian cụ thể cho vị trí thuộc domain đó —
     cộng các khoảng đó, ghi cách tính vào comment cạnh dòng. Không có mốc → `null`.
   - `roles`, `certifications`: chép nguyên văn. `project_evidence`: `"CV: <trích nguyên văn>"`.
   - Xếp kinh nghiệm vào 5 domain là phán đoán của Claude → vị trí nào không rõ thuộc domain nào,
     ghi comment `# ? chưa chắc domain — bạn xác nhận` thay vì đoán im lặng.
   - `preferences` và `confirmed_gaps`: CV hiếm khi ghi → để trống như template, đánh dấu để
     người dùng tự điền. Không suy ra mong muốn lương/địa điểm từ địa chỉ trên CV.
   - **Không chép** số điện thoại, email, địa chỉ nhà, ngày sinh, ảnh — profile không cần, và
     file này nằm lâu trên đĩa.
4. **Kiểm trích dẫn bằng code** — `python3 scripts/cv_ingest.py check --profile profile.yml --cv-text runs/state/cv_text.txt`.
   Có mục `evidence_not_in_cv` → sửa (chép lại đúng nguyên văn, hoặc bỏ mục đó) rồi chạy lại cho
   tới khi `ok: true`. Không gửi người dùng bản chưa qua check.
5. **Dừng chờ duyệt** (cổng người — `human_gates/README.md`): gửi `profile.yml` cho người dùng
   kèm tóm tắt 3-5 dòng (bao nhiêu kỹ năng/domain đã chép, mục nào đánh dấu chưa chắc, mục nào
   để trống cần họ điền, đã lưu bản cũ ở đâu). **Chưa quét việc.** Khi người dùng OK (hoặc sửa
   xong): đổi `review_status` thành `"đã duyệt"`, rồi mới tiếp tục §0 bước 2. Người dùng vắng
   mặt (lượt chạy theo lịch) → dừng ở đây, không quét bằng profile chưa duyệt.

## 0.5. Dọn kết quả lần chạy trước (mặc định cho mọi lượt mới)

Người dùng muốn mỗi lần chạy skill là một lượt tìm sạch, không muốn kết quả cũ tồn đọng lẫn
vào kết quả mới. Quy tắc đầy đủ ở `runs/README.md`; tóm tắt để thi hành:

Trước khi tạo `fetch_plan` (và trước khi tạo task list ở §1), nếu §0 mục 3 xác định đây là
lượt mới (không phải resume):

1. Nếu tồn tại `runs/state/job-store.json` hoặc `runs/state/doc-fingerprints.json`: **copy hai
   file này sang `runs/_archive/<run_id_cũ>/` trước, rồi mới xoá bản ở `runs/state/`** (SỬA
   15/12/2026). `job-store.json` là nơi duy nhất giữ `jd_text`, `fit` và `evidence_refs` — xoá
   thẳng là mất sạch nội dung JD đã đọc và lượt sau phải fetch lại từ đầu. Bản copy chỉ để tra
   cứu, KHÔNG dùng làm carry-forward.
2. Nếu tồn tại các thư mục `runs/<run_id_cũ>/` từ lần chạy trước: di chuyển (không xoá nội
   dung) sang `runs/_archive/<run_id_cũ>/` — đặc biệt giữ nguyên mọi file trong
   `outputs/human-ok/` vì đó là báo cáo người dùng đã duyệt.
3. **KHÔNG đụng vào** `profile.yml` (trừ luồng CV ở §0.2) và `runs/state/confirmations.yml` — hai file này là hồ sơ
   cá nhân, giữ nguyên qua mọi lần chạy (`schema/run-state.md`).
4. Báo ngắn gọn cho người dùng: "Đã dọn kết quả lượt chạy trước (`<run_id_cũ>`), bắt đầu quét
   mới sạch cho `<run_id>`." — đừng âm thầm làm việc này, người dùng cần biết vì sao số liệu
   không cộng dồn với lần trước.

## 1. Hiện tiến độ — dùng task list, không chỉ dòng log

**Bắt buộc dùng task list của Cowork (`TaskCreate`/`TaskUpdate`) làm cơ chế hiển thị chính**:
nó đứng yên trên màn hình suốt quá trình chạy, không trôi theo log dài.

Ngay khi bắt đầu chạy (sau khi qua §0 và §0.5), gọi `TaskCreate` để tạo đủ các task sau, theo
đúng thứ tự (điều chỉnh số đợt nếu người dùng chỉ muốn chạy ít hơn 3 đợt):

```
Đợt 1 · Phase 1 — Thu thập & trích xuất
Đợt 1 · Phase 2 — So khớp hồ sơ
Đợt 2 · Phase 1 — Thu thập & trích xuất
Đợt 2 · Phase 2 — So khớp hồ sơ
Đợt 3 · Phase 1 — Thu thập & trích xuất
Đợt 3 · Phase 2 — So khớp hồ sơ
Kiểm tra báo cáo (report_verifier)
Xuất Excel
Chờ bạn xác nhận / duyệt
```

Quy tắc cập nhật:

- Trước khi bắt đầu một task: `TaskUpdate` `status: in_progress`. Trong lúc chạy các node bên
  trong task đó (vd trong "Đợt 1 · Phase 1" có `source_worker` → `extractor` →
  `data_quality_verifier` → `reducer(phase1)`), cập nhật `activeForm` mỗi khi chuyển node để
  người dùng thấy chi tiết đang chạy tới đâu ngay trong spinner của task đó, ví dụ:
  `activeForm: "source_worker → itviec (devops) — đang tìm..."`, rồi
  `activeForm: "reducer(phase1) — Jobs_Found=9 · Jobs_Readable=8 · JD_Completeness=86.1%"`.
- Khi một task xong: `TaskUpdate` `status: completed` NGAY, đừng gộp cập nhật ở cuối — người
  dùng cần thấy tiêu đề đổi trạng thái theo thời gian thực suốt cả quá trình, không phải một
  lần dồn ở cuối.
- Task "Xuất Excel" chỉ chuyển `completed` sau khi `recalc.py` báo `total_errors: 0` (xem §4).
- Không xoá task đã tạo giữa chừng — nếu người dùng đổi ý (vd chỉ muốn 1 đợt), đánh dấu các
  task đợt còn lại là `completed` kèm ghi chú trong `activeForm` là "đã bỏ qua theo yêu cầu",
  đừng âm thầm biến mất khỏi danh sách.

Ngoài task list, vẫn có thể in thêm một dòng log ngắn khi có con số quan trọng vừa tính xong
(6 anchor, 3 metric tiến độ — xem `observability/metrics.md`) để người dùng có bản ghi dạng
text trong chat — nhưng đó là phụ, task list mới là nơi người dùng nhìn vào để biết "đang ở
bước nào" xuyên suốt.

## 2. Vòng lặp 3 đợt trong một lần chạy

Mỗi lần được gọi = chạy đủ 3 đợt liên tiếp trong cùng phiên (trừ khi người dùng nói "chỉ chạy
1 đợt thôi" hoặc phiên bị ngắt giữa chừng — khi đó hỏi có muốn resume cùng `run_id` không).
Chi tiết đầy đủ về nhóm nguồn theo từng đợt ở `runs/README.md`:

- **Đợt 1** — quét nguồn dễ truy cập trước theo domain scope: `itviec`, `topcv`, `indeed`,
  `vietnamworks`.
- **Đợt 2** — thêm `linkedin`, `social`; đồng thời carry-forward toàn bộ kết quả đợt 1 (không
  đọc lại JD cũ trừ khi `content_hash` đổi).
- **Đợt 3** — quét bù + xác minh: (a) domain×nguồn nào ở 2 đợt trước có `jobs_new` thấp hoặc
  `fetch_status=partial/blocked_by_site` thì thử lại một lần; (b) chạy nguồn **`careers`** theo
  mục "Nguồn careers" ngay dưới đây — bắt buộc, không phải tuỳ chọn; domain×nguồn đã đầy đủ thì
  bỏ qua để tiết kiệm token.

Lưu ý: carry-forward ở đây chỉ áp dụng **giữa 3 đợt trong cùng một lượt chạy** — không áp
dụng giữa các lượt chạy khác nhau nữa, vì mỗi lượt chạy mới đã được dọn sạch ở §0.5.

Mỗi đợt chạy đủ Phase 1 → Phase 2 → `reducer.py phase1` rồi `phase2` (xem §4) trước khi sang
đợt kế — không gộp cả 3 đợt cào xong rồi mới so khớp một lần, vì mất khả năng carry-forward
đúng nghĩa.

### Cách cào tin (Phase 1, node `source_worker`)

Với mỗi domain × nguồn được giao trong đợt:

0. Ghi `runs/<run_id>/cell-status.json` cho ô `<domain>:<source>` này thành `running` **NGAY
   TRƯỚC** khi bắt đầu bước 1 dưới đây — không ghi sau khi đã tìm/mở trang. Đây là cách duy
   nhất để một lần chạy bị ngắt giữa chừng không để lại ô ở trạng thái `pending` giả (trông
   như chưa từng chạy dù đã tốn token) — xem `schema/run-state.md`. Sau khi `extractor` +
   `data_quality_verifier` xong cho ô này, ghi lại thành `done` (hoặc `failed` nếu toàn bộ ô
   này chỉ ra `fetch_status=blocked_by_site` không đọc được gì).
1. Dùng `WebSearch` với từ khoá theo `graph-spec.md §2` (`keywords_by_domain`), giới hạn theo
   site (vd `site:itviec.com`, `site:topcv.vn`, `site:linkedin.com/jobs`, `site:vn.indeed.com`,
   `site:vietnamworks.com`) để tìm danh sách tin. Thêm từ khoá địa điểm ("Hà Nội" HOẶC
   "Đà Nẵng" HOẶC remote) vào câu tìm khi site hỗ trợ lọc theo địa điểm, để giảm số tin ngoài
   phạm vi phải mở ra rồi mới loại — nhưng đây chỉ là tối ưu tìm kiếm, bước lọc thật sự vẫn là
   `location_in_scope` ở `data_quality_verifier` (đừng tự loại tin ngay ở bước này chỉ vì
   không thấy từ khoá địa điểm trong tiêu đề tìm kiếm).
2. Với mỗi kết quả có vẻ liên quan và **chưa nằm trong `known_job_hashes`** (đã cào ở đợt/lần
   chạy trước), mở trang bằng `WebFetch` hoặc công cụ trình duyệt (`mcp__claude-in-chrome__*`,
   nếu cần trang cần tương tác/JS) để đọc JD đầy đủ.
2b. **Kiểm bản lưu cũ trước khi tin vào JD vừa đọc (MỚI 15/12/2026).** Công cụ fetch thường kèm
   ghi chú kiểu `retrieved_at: <ngày> (stored copy)`. Chép mốc đó vào `retrieved_at`; nếu nó cũ
   hơn ngày chạy quá `stale_cache_max_age_days` (`constraints/budget.yml`, mặc định 30 ngày) thì
   ghi `fetch_status = "stale_cache"` và **không** tự suy ra `expired_suspect` — xem
   `failure_policies/per-node.md §2b`. Đừng fetch lại chính URL đó để "lấy bản mới"; đi đường
   `careers` bên dưới. Lý do luật này tồn tại: run `2026-12-14-r01` để lọt 2 tin đã đóng vào top
   khuyến nghị vì Indeed trả bản lưu 2 tháng tuổi mà vẫn bị ghi là `ok`.
3. Nếu trang chặn (đăng nhập, captcha, chặn bot, 403...): ghi `fetch_status = "blocked_by_site"`
   và **dừng ở đó** — không thử đăng nhập giả, không lách captcha, không đổi user-agent để né
   chặn. Đây là ranh giới ToS, giữ đúng tinh thần "degrade visibly" (`failure_policies/per-node.md`).
4. LinkedIn thường chặn crawl trực tiếp mạnh nhất — ưu tiên dùng kết quả tìm kiếm công khai
   (snippet từ WebSearch) làm JD tối thiểu nếu không mở được trang đầy đủ; đánh dấu
   `fetch_status = "partial"` và ghi rõ trong báo cáo là dữ liệu chưa đầy đủ, đừng suy diễn
   phần còn thiếu.

### Nguồn `careers` — trang tuyển dụng của chính công ty (MỚI 15/12/2026)

Trang tuyển dụng của công ty là **nguồn sự thật cuối cùng** về việc một tin còn sống hay không:
job board có thể giữ tin đã gỡ hàng tháng. Nhưng quét mù mọi công ty thì vô hạn, nên nguồn này
chỉ chạy **có mục tiêu**, ở đợt 3:

1. **Chọn công ty cần kiểm**, theo đúng thứ tự ưu tiên, dừng khi hết ngân sách đợt 3:
   - (a) tin có `fetch_status = "stale_cache"` — bắt buộc kiểm, vì không kiểm thì tin bị loại
     khỏi bảng và có thể mất một cơ hội thật;
   - (b) tin có `match_confidence ≥ careers_verify_min_confidence` (`constraints/budget.yml`,
     mặc định 75) mà `deadline_date` trống — **bắt buộc kiểm**, vì từ 15/12/2026 tin không ghi
     hạn không còn nằm trong bảng chính: không kiểm là đẩy thẳng tin fit cao nhất sang sheet
     "Chưa rõ hạn". Khi mở trang careers, **ưu tiên tìm cho ra `deadline_date`**; tìm được thì
     ghi vào job và `expired_suspect = false`, tin quay lại bảng chính;
   - (c) công ty có từ 2 tin trở lên trong `job-store.json` — trang careers của họ thường còn
     vị trí khác cùng domain chưa lên job board.
2. **Tìm trang**: `WebSearch` với `<tên công ty> tuyển dụng` hoặc `<tên công ty> careers`; ưu
   tiên domain chính của công ty. Không đoán URL theo mẫu (`/tuyen-dung/`, `/careers/`) rồi fetch
   mò — tên miền sai sẽ trả trang rác hoặc trang giả mạo.
3. **Đọc và kết luận**, chỉ ba khả năng, không có khả năng thứ tư:

   | Trang công ty cho thấy | Ghi |
   |---|---|
   | Vị trí còn trên trang, còn cách nộp (form/email) | `fetch_status = ok`, `expired_suspect = false` nếu trang ghi hạn còn, `null` nếu không ghi; cập nhật `jd_url` trỏ về trang công ty và `full_address`/`deadline_date` nếu trang có |
   | Trang báo tin không tồn tại / không xem được / đã đóng | `expired_suspect = true`, chép nguyên câu thông báo vào `listing_status_raw` kèm ngày kiểm |
   | Không tìm thấy trang careers, hoặc trang có nhưng không liệt kê vị trí nào tương ứng | **KHÔNG** kết luận gì: giữ nguyên trạng thái cũ, ghi vào "Việc chưa xong". Trang careers thiếu vị trí không chứng minh tin đã đóng — nhiều công ty chỉ đăng trên job board |

4. **Tin mới tìm thấy trên trang careers** (không có ở job board) vẫn đi qua `extractor` +
   `data_quality_verifier` + `fit_comparator` như mọi tin khác, với `source: "careers"`. Phạm vi
   địa lý và domain scope áp dụng y hệt — nguồn mới không nới frozen rule #6.
5. Nguồn này **không thay** job board: nó chỉ xác minh và bổ sung. Đừng bỏ đợt 1/2 để chạy thẳng
   `careers`, vì không có danh sách công ty thì không có gì để kiểm.

### Trích xuất (node `extractor`)

Với mỗi JD đọc được, trích thành object theo schema `JobRequirement` — field list đầy đủ ở
`schema/job-requirement.md` (`title, company, domain, skills_required[], skills_nice[],
years_exp, location, full_address, salary, work_mode, jd_url, posted_date,
deadline_date, listing_status_raw, jd_text, content_hash`). Giữ
nguyên đoạn mô tả yêu cầu (`jd_text`) để tính `content_hash` và để `fit_comparator` trích dẫn
evidence sau này — đừng chỉ tóm tắt rồi vứt bản gốc.

**Địa chỉ đầy đủ:** nếu JD có ghi địa chỉ chi tiết (số nhà, đường, quận/phường — không chỉ tên
thành phố), trích nguyên văn vào `full_address`. Nếu JD chỉ ghi tên thành phố/tỉnh ("Hà Nội",
"Đà Nẵng"...) thì để `full_address` trống và chỉ điền `location` — đừng tự thêm địa chỉ chi
tiết không có thật.

**Hai mốc thời gian, tách riêng:**
- `posted_date` — ngày đăng tin.
- `deadline_date` — hạn nộp hồ sơ, CHỈ điền nếu JD có ghi rõ ràng. Ưu tiên ghi dạng
  `YYYY-MM-DD` (script cũng đọc được `DD/MM/YYYY`) — hạn nộp là căn cứ để loại tin hết hạn.

(Ngày bắt đầu nhận hồ sơ không còn trích — người dùng đã bỏ cột này khỏi báo cáo, 28/10/2026.)

Nếu trang tự hiện nhãn kiểu "hết hạn"/"đã đóng"/"ngừng tuyển"/"còn tuyển", chép nguyên nhãn đó
vào `listing_status_raw`. Không có `deadline_date` lẫn `listing_status_raw` thì để trống —
đừng tự bịa hạn nộp hồ sơ hay tự đoán tin còn hiệu lực hay không.

### Kiểm chất lượng (node `data_quality_verifier`)

Gán trạng thái cho các field quan trọng (`skills_required`, `years_exp`, `location`,
`work_mode`): `present` (có, cụ thể) / `vague` (nhắc tới nhưng không cụ thể, vd "kinh nghiệm
làm việc") / `stale` (tin đăng quá 60 ngày) / `absent` (không có). Việc này ảnh hưởng
`JD_Completeness` — đừng lạc quan hoá, `vague` không được tính là `present`.

Đồng thời tính `expired_suspect` theo đúng bảng ưu tiên bằng chứng ở
`failure_policies/per-node.md §2`: `true` nếu `listing_status_raw` nói tin đã đóng, hoặc
`deadline_date` đã qua ngày chạy; `false` nếu có bằng chứng ngược lại (còn hạn/còn tuyển);
`null` nếu không có `listing_status_raw` lẫn `deadline_date`. **`stale` và `expired_suspect`
là hai việc khác nhau — không suy ra cái này từ cái kia.** Một tin đăng lâu (`stale`) chưa
chắc đã hết hạn tuyển; ngược lại một tin mới đăng vẫn có thể đã đóng sớm. Không có bằng chứng
trực tiếp thì để `null`, đừng đoán theo tuổi tin.

**Lọc theo địa lý — `location_in_scope`:** phân loại theo ba nhánh quyết định ở
`docs/location-taxonomy.md §2` — `true` nếu ở Hà Nội/Đà Nẵng, một tỉnh lân cận trong danh
sách, hoặc `work_mode=remote` không giới hạn vùng; `false` nếu địa điểm rõ ràng ở ngoài phạm
vi (vd "TP.HCM", "Cần Thơ" không phải remote); `null` nếu địa điểm không đủ cụ thể để ước
lượng. Job có `location_in_scope = false` KHÔNG bị vứt bỏ hoàn toàn khỏi `job-store.json` (vẫn
dedupe/carry-forward bình thường) nhưng sẽ bị loại khỏi bảng xếp hạng chính khi xuất Excel
(xem §4 dưới).

## 3. So khớp với hồ sơ (Phase 2)

### `profile_loader`

Từ chối chạy nếu `profile.yml` có `review_status: "chờ duyệt"` — profile chép từ CV chưa được
người dùng duyệt không được làm bằng chứng (§0.2). Đọc `profile.yml` + `confirmations.yml` (nếu có từ lần chạy trước). Chuẩn hoá thành danh sách
skill/kinh nghiệm theo domain, mỗi mục kèm `evidence_refs` trỏ đúng vị trí trong hai file này
(vd `profile.yml#experience[0].tools_used[1]`). Không đọc field nào ngoài hai file này làm
bằng chứng kinh nghiệm.

### `fit_comparator` ×3 trục (chạy song song, độc lập, không đọc kết quả của nhau)

Chi tiết schema đầy đủ ở `schema/fit-assessment.md`:

- `skills_axis` — so `skills_required`/`skills_nice` của JD với `tools_used` trong
  `profile.yml`. Khớp = tên kỹ năng trùng (hoặc rõ ràng là cùng công cụ) **và** có
  `evidence_refs`. Không khớp mà JD yêu cầu → vào `missing[]`.
- `experience_axis` — so `years_exp` JD với `years` theo domain, cộng `certifications`.
- `context_axis` — so `location`/`work_mode`/`salary` JD với `preferences` trong `profile.yml`.

Nếu JD yêu cầu một kỹ năng/điều kiện mà `profile.yml` không nhắc tới và cũng chưa có trong
`confirmations.yml`, phân loại theo **bảng ở `schema/fit-assessment.md`** (SỬA 15/12/2026 — luật
cũ xếp tất cả vào `route: ask_user` khiến `skills_missing` luôn rỗng và cột lời khuyên luôn báo
"Khớp tốt" dù hồ sơ thiếu nửa yêu cầu):

- **Kỹ năng / công cụ / bằng cấp / chứng chỉ** → `missing` kèm `reason: "not_evidenced"`, diễn
  đạt là **"chưa thể hiện trong hồ sơ"** (không bao giờ "bạn không biết X"), **và** đưa vào
  `pending_questions` để người dùng xác nhận.
- **Mong muốn cá nhân** (lương, hình thức làm việc, cấp bậc), **điều kiện mơ hồ**, hoặc **domain
  mà `profile.yml` không có khối nào** → `route: ask_user`, không tính vào `matched` lẫn
  `missing`.

Đừng dừng cả node lại vì một câu hỏi — tiếp tục so khớp các JD khác.

### `fit_verifier` + `evidence_gate`

`fit_verifier`: chặn mọi `matched: true` không kèm `evidence_refs` — trả lỗi thi hành nếu thấy
(đây là lỗi của chính Claude khi thi hành sai, không phải trạng thái hợp lệ). Chi tiết ở
`verifiers/README.md`.
`evidence_gate`: route `full/degraded/halt` riêng theo từng trục, dựa trên tỷ lệ JD có đủ dữ
liệu để chấm trục đó (ngưỡng: ≥80% full, 50-79% degraded, <50% halt cho trục đó — JD vẫn hiện
trong báo cáo nhưng trục đó ghi rõ "chưa đủ căn cứ").

### `synthesis`

Chạy `python3 scripts/fit_score.py --store runs/state/job-store.json` để tính
`match_confidence`, `gain`, `effort`, `opportunity_score` (MỚI 15/12/2026 — **Claude không tự
tính các con số này nữa**; công thức ở `rubric/fit-rubric.md §1`, nơi thi hành là script, để hai
lượt chạy trên cùng dữ liệu không ra hai kết quả). Script thoát mã 2 nếu có `matched` thiếu
`evidence_refs` — đó là lỗi thi hành của `fit_comparator`, sửa rồi chạy lại, đừng bỏ qua.
**Không được gộp hai con số này thành một điểm duy nhất hay một hạng duy nhất** — Excel xuất
ra phải có hai cột riêng.

Cột `advice` (lời khuyên — nên làm gì tiếp) và cột `assessment` (đánh giá — hiện trạng khớp
đến đâu) trong Excel đều do `scripts/export_excel.py` tự sinh bằng bảng/mẫu cố định ở
`rubric/fit-rubric.md §2` và `§3` (chi tiết thi hành ở `reducers/README.md`) — Claude KHÔNG tự
viết câu lời khuyên hay câu đánh giá tự do cho từng job, chỉ cần đưa đúng các input đã có
(`expired_suspect`, `match_confidence`, `skills_matched`, `skills_missing`) vào
`export_input.json` cho script tính. `opportunity_score` cũng kèm nhãn "Mức ưu tiên" (Cao/
Trung bình/Thấp/Chưa đủ dữ liệu) theo bảng ở `rubric/fit-rubric.md §1` — script tính, không
phải Claude tự xếp hạng bằng cảm tính. Nếu thấy cần một loại lời khuyên/đánh giá khác quy tắc
đã liệt kê, sửa `rubric/fit-rubric.md` trước, đừng tự thêm câu chữ ngoài bảng ngay trong lúc
chạy.

## 4. Chạy reducer và export (code làm, không phải model tự đếm)

Sau mỗi đợt, sau Phase 1:

```bash
python3 scripts/reducer.py phase1 \
  --new-jobs <tmp>/new_jobs_loop<n>.json \
  --prev-store runs/state/job-store.json \
  --run-id <run_id> \
  --out-store runs/state/job-store.json \
  --out-anchors runs/<run_id>/anchors_partial_loop<n>.json
```

(Bỏ `--prev-store` nếu đây là lần chạy `full` đầu tiên, không có state trước.)

Sau Phase 2 của đợt đó, chạy `scripts/fit_score.py` (xem §3 `synthesis`) để chấm điểm từ field
`fit` đã gắn, **rồi mới** chạy reducer:

```bash
python3 scripts/reducer.py phase2 \
  --store runs/state/job-store.json \
  --anchors-partial runs/<run_id>/anchors_partial_loop<n>.json \
  --out-anchors runs/<run_id>/anchors_loop<n>.json
```

In nguyên JSON script trả về làm dòng tiến độ (§1) — không tự tính lại các con số này bằng
tay, script đã đếm rồi. Việc script làm thay model được liệt kê đầy đủ ở `reducers/README.md`.

Sau đợt 3 (hoặc sau đợt cuối cùng người dùng yêu cầu chạy), lắp dữ liệu cuối vào
`export_input.json` (schema ở đầu `scripts/export_excel.py`) — nhớ đưa đủ `search_keyword`,
`scan_date`, `domains_scanned` ở cấp gốc, và `full_address`, `deadline_date`,
`expired_suspect`, `location_in_scope` cho mỗi job. Script tự:
- loại khỏi bảng chính job `location_in_scope=false` (đếm vào `jobs_excluded_by_location`),
  job `expired_suspect=true` (`jobs_excluded_expired`) và job `fetch_status ≠ ok`
  (`jobs_excluded_unreadable`);
- **tách tin không ghi hạn sang sheet riêng (SỬA 15/12/2026).** Sheet `Tin còn hạn` chỉ gồm job
  `expired_suspect = false` — tức JD có ghi hạn nộp và hạn chưa qua, hoặc trang ghi rõ còn tuyển.
  Job `expired_suspect = null` (JD không ghi hạn) sang sheet `Chưa rõ hạn`, đếm vào
  `jobs_unknown_deadline`. **Không vứt bỏ chúng**: không ghi hạn không phải là hết hạn, và phần
  lớn tin Indeed lẫn trang careers công ty không bao giờ ghi hạn. Mọi thống kê khác của báo cáo
  (Top 3 nên apply, biểu đồ, sheet Khoảng trống kỹ năng) tính trên sheet `Tin còn hạn`;
- sắp bảng theo Mức ưu tiên → Độ tin cậy → hạn nộp gần trước;
- tự tính sheet "Khoảng trống kỹ năng" từ `skills_matched`/`skills_missing` của các tin trong
  bảng và **gộp** theo `docs/skill-taxonomy.yml`: cùng kỹ năng khác cách viết (K8s = Kubernetes),
  cùng nhóm (AWS/Azure/GCP → Cloud), cùng tên khác domain. Không cần tự lắp `skill_gaps`; giữ
  nguyên tên kỹ năng như JD viết, script tự chuẩn hoá. Muốn thêm alias/nhóm thì sửa file
  taxonomy, đừng gộp tay;
- trình bày dạng dashboard tông trung tính (trắng/xám, chỉ Mức ưu tiên, hạn nộp ≤7 ngày và
  "Còn hạn" có màu): sheet Tổng quan có thẻ 6 anchor, phân bố mức ưu tiên,
  khối "Nên apply trước · Top 3" và 2 biểu đồ (số tin theo mức ưu tiên, top kỹ năng còn thiếu —
  số liệu nguồn ở sheet "Dữ liệu biểu đồ"); Độ tin cậy có data bar, mọi nhãn
  màu đều kèm ký hiệu + chữ. Claude không cần tự định dạng gì thêm;
- đặt tên file `<từ-khoá-không-dấu>_<YYYY-MM-DD>.xlsx` (vd `devops-ha-noi_2026-10-28.xlsx`),
  trùng tên thì thêm `_2`, `_3`.

Claude không cần tự lọc, tự sắp hay tự đặt tên trước khi ghi JSON. Chạy (script in ra JSON có
đường dẫn file thật ở khoá `out` — dùng đúng đường dẫn đó cho recalc và gửi file):

```bash
python3 scripts/export_excel.py --data export_input.json --out-dir runs/<run_id>/outputs/pending/
python3 /mnt/skills/public/xlsx/scripts/recalc.py <đường dẫn ở khoá "out">
```

Nếu JSON script in ra có `warnings` không rỗng, chép nguyên các cảnh báo đó vào tóm tắt gửi
người dùng — đừng bỏ qua. Kiểm `recalc.py` trả `status: success` và `total_errors: 0` trước khi gửi file — nếu có lỗi,
sửa rồi chạy lại, đừng gửi file có công thức lỗi.

## 5. report_verifier — 11 check trước khi cho người dùng đọc

Chạy đủ 11 mục ở `verifiers/README.md` trước khi coi báo cáo là bản nháp hoàn chỉnh. Đặc
biệt: không JD nào `fetch_status ≠ ok` hoặc `location_in_scope = false` được lọt vào bảng xếp
hạng chính; `match_confidence` và `opportunity_score` phải là hai cột riêng (kèm nhãn dễ
hiểu); không tin nào `expired_suspect = true` lọt vào bảng; mỗi job hiện ngày đăng, hạn nộp
và địa chỉ đầy đủ nếu có; nếu là lượt chạy mới, báo cáo
phải nói rõ đã dọn kết quả lượt trước (§0.5).

## 6. Human gate — không tự publish, và chỉ gửi đúng một file

Chi tiết đầy đủ ở `human_gates/README.md`. Chỉ `SendUserFile`/`present_files` **duy nhất**
file Excel báo cáo (`<từ-khoá>_<ngày-quét>.xlsx`). Mọi file khác — `job-store.json`, `anchors_loop*.json`,
`doc-fingerprints.json`, `confirmations.yml`... — ở lại trong `runs/` để làm cache cho lần
chạy sau, **không gửi cho người dùng**, kể cả khi họ hỏi xem "file trung gian" trừ khi họ chủ
động yêu cầu xem một file cụ thể để debug.

1. Ghi `<từ-khoá>_<ngày-quét>.xlsx` vào `runs/<run_id>/outputs/pending/`.
2. Nếu có `pending_questions`, hỏi người dùng gộp lại (AskUserQuestion nếu đang tương tác,
   hoặc để trống cột D sheet "Cần bạn xác nhận" nếu người dùng đang vắng mặt) — đừng tự trả
   lời hộ.
3. Gửi **chỉ file Excel** cho người dùng kèm tóm tắt 3-4 dòng: đợt nào đã chạy, 6 anchor, và
   top vài JD ưu tiên theo `opportunity_score` — không nhắc lại toàn bộ nội dung file, người
   dùng tự mở xem.
4. Khi người dùng xác nhận đã đọc và trả lời xong các câu hỏi còn thiếu, ghi câu trả lời vào
   `confirmations.yml` (định dạng ở `assets/confirmations.template.yml`) để lần chạy sau
   không hỏi lại, rồi coi file trong `outputs/pending/` là kết quả cuối.

## 7. Giảm token — trong một lượt chạy, không còn cộng dồn qua nhiều lượt

Mặc định mọi lượt gọi skill là một lượt sạch (§0.5), nên carry-forward xuyên-lượt không còn là
mặc định — chi tiết ở `runs/README.md`. Token vẫn được tiết kiệm, nhưng chỉ trong nội bộ một
lượt chạy (giữa 3 đợt):

- Trong cùng một lượt chạy, trước khi mở một JD bằng `WebFetch`/trình duyệt ở đợt 2 hoặc 3,
  kiểm `content_hash` (tính trên tiêu đề + công ty + địa điểm — xem `reducers/README.md`) đã
  có trong `runs/state/job-store.json` của **lượt hiện tại** với `fetch_status=ok` chưa; nếu
  có và không có dấu hiệu JD đã sửa, **carry-forward, đừng đọc lại**.
- `fan_out_width_phase1 = 4` (`constraints/budget.yml`): đừng mở quá 4 nguồn cùng lúc trong
  một batch tìm kiếm — chia batch nếu domain scope rộng (giờ tối đa 30 ô domain×source, xem
  `graph-spec.md §3`).
- Nếu một domain×nguồn `blocked_by_site` liên tiếp 3 đợt, ngừng thử lại — ghi vào "Việc chưa
  xong" thay vì lặp lại vô ích (xem `failure_policies/per-node.md`).
- Nếu người dùng chủ động xin `incremental` xuyên-lượt (không dọn job-store cũ), làm theo
  `runs/README.md` mục dọn kết quả cũ (bước 4) và nói rõ đang ở chế độ cộng dồn thay vì mặc
  định.

## 8. Chín frozen rule (bắt buộc, xem đầy đủ ở `constraints/frozen-rules.md`)

Rút gọn để nhớ khi thi hành: (1) không claim khớp mà thiếu evidence_refs · (2) không trích
JD chưa đọc được · (3) không trộn `match_confidence` với `opportunity_score` · (4) 6 anchor +
3 metric tiến độ luôn ở đầu báo cáo · (5) chỉ người dùng được duyệt & publish · (6) không tự
mở rộng ngoài 5 domain / 6 nguồn / phạm vi địa lý đã định (`graph-spec.md §2`,
`docs/location-taxonomy.md`) · (7) bằng chứng chưa xác nhận không tính ngang bằng chứng đã xác
nhận · (8) không khuyên học kỹ năng X khi chưa biết baseline hiện tại của người dùng ở kỹ năng
đó · (9) `content_hash` đổi thì bắt buộc đọc lại, cache không được lách bằng chứng.

## 9. Cấu trúc thư mục project và thư mục làm việc

Cấu trúc file của **project jobfit-graph** (11 lớp) đã liệt kê đầy đủ ở `graph-spec.md §0`.
Cấu trúc **thư mục làm việc** (nơi ghi kết quả khi thật sự chạy skill, khác với thư mục
project) mô tả chi tiết ở `runs/README.md` — tóm tắt:

```
<thư mục làm việc>/
  profile.yml                    ← người dùng điền, hoặc Claude chép từ CV PDF rồi người dùng duyệt (§0.2)
  runs/
    state/
      job-store.json             ← tích luỹ TRONG một lượt chạy, bị xoá khi bắt đầu lượt mới (§0.5)
      confirmations.yml          ← giữ nguyên qua mọi lượt chạy, KHÔNG bị xoá
    <run_id>/
      cell-status.json           ← pending/running/done/failed từng ô domain×source, reset mỗi đợt (schema/run-state.md)
      anchors_loop1.json
      anchors_loop2.json
      anchors_loop3.json
      outputs/
        pending/
          <từ-khoá>_<ngày-quét>.xlsx   ← vd devops-ha-noi_2026-10-28.xlsx
        human-ok/                ← người dùng tự move file vào đây khi đã duyệt
    _archive/
      <run_id_cũ>/                ← lượt chạy trước, được di chuyển vào đây ở §0.5 thay vì xoá cứng
        job-store.json            ← bản copy trước khi xoá (15/12/2026) — tra cứu jd_text/fit/evidence_refs của báo cáo cũ
        doc-fingerprints.json     ← bản copy trước khi xoá
      profile-<ngày>.yml          ← profile cũ, lưu lại khi tạo profile mới từ CV (§0.2)
```

Nếu người dùng chưa có các file trên trong thư mục kết nối, tạo mới từ `assets/*.template.yml`
và nói rõ đã tạo ở đâu — đừng âm thầm tạo trong một thư mục khác họ không biết.
