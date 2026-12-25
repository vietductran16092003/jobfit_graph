# runs/README.md — Dữ liệu theo lần chạy

Lớp **10 · Dữ liệu theo lần chạy** của jobfit-graph (tương ứng lớp "Dữ liệu theo hệ thống"
trong SA-KT-01 — nhưng jobfit-graph chỉ có một "hệ thống" duy nhất — bạn — nên đơn vị cô lập ở
đây là **lần chạy** (`run_id`), không phải `system_id`).

## Cấu trúc thư mục làm việc

```
<thư mục làm việc>/
  profile.yml                    ← người dùng điền, hoặc Claude chép từ CV PDF rồi người dùng duyệt (SKILL.md §0.2)
  runs/
    state/
      job-store.json             ← tích luỹ TRONG một lượt chạy; khi bắt đầu lượt mới: COPY sang _archive/<run_id_cũ>/ rồi mới xoá (15/12/2026)
      confirmations.yml          ← giữ nguyên qua mọi lượt chạy, KHÔNG bị xoá
    <run_id>/
      cell-status.json            ← trạng thái pending/running/done/failed từng ô domain×source, reset mỗi đợt — xem schema/run-state.md
      anchors_loop1.json
      anchors_loop2.json
      anchors_loop3.json
      outputs/
        pending/
          <từ-khoá>_<ngày-quét>.xlsx   ← vd devops-ha-noi_2026-10-28.xlsx
        human-ok/                ← tuỳ chọn, xem human_gates/README.md
    _archive/
      <run_id_cũ>/                ← lượt chạy trước, di chuyển vào đây khi bắt đầu lượt mới
      profile-<ngày>.yml          ← profile cũ, lưu lại khi gửi CV mới (SKILL.md §0.2)
```

## Ba chế độ chạy

| Chế độ | Việc hệ làm | Dùng khi nào |
|---|---|---|
| `full` | Bỏ qua cache, cào lại toàn bộ 30 ô domain×source | Mặc định cho MỌI lần chạy mới (mục dưới), hoặc khi đổi `domain-scope`/`location_scope` |
| `incremental` | Chỉ cào ô có khả năng có tin mới; carry-forward JD cũ theo `content_hash` | CHỈ khi người dùng chủ động yêu cầu không dọn kết quả cũ |
| `targeted` | Chỉ domain/nguồn bạn chỉ định | Muốn đào sâu một domain cụ thể (trong lần chạy hiện tại) |

## Dọn kết quả cũ khi bắt đầu MỘT LẦN CHẠY MỚI (mặc định từ 04/09/2026)

Trước đây hệ thống mặc định giữ `job-store.json` qua các lần gọi skill khác nhau để chạy
`incremental` tiết kiệm token. Người dùng đã yêu cầu đổi lại: **mỗi lần gọi skill là một lượt
tìm mới, sạch** — không muốn kết quả cũ tồn đọng và trộn lẫn với kết quả mới.

Quy tắc, áp dụng ở node `intake` trước khi tạo `fetch_plan`:

1. Xác định đây là **lần chạy mới** hay **resume một lần chạy bị ngắt giữa chừng** (cùng
   `run_id`, người dùng nói "chạy tiếp"/"resume")? Chỉ resume mới được giữ nguyên
   `job-store.json` và `runs/<run_id>/` hiện có.
2. Nếu là lần chạy mới (mặc định khi người dùng không nói gì khác):
   - **COPY `runs/state/job-store.json` và `runs/state/doc-fingerprints.json` vào
     `runs/_archive/<run_id_cũ>/` TRƯỚC, rồi mới xoá bản ở `runs/state/`** (SỬA 15/12/2026).
     Thứ tự này bắt buộc: `job-store.json` là nơi **duy nhất** giữ `jd_text`, `fit` và
     `evidence_refs` của mọi JD đã đọc; `runs/<run_id>/` chỉ có anchors. Luật cũ archive thư mục
     run mà xoá thẳng job-store, nên mỗi lượt mới làm bốc hơi toàn bộ nội dung JD đã đọc — lượt
     `2026-12-15-r01` phải fetch lại 16 trang chỉ vì chuyện này. Bản copy KHÔNG được dùng làm
     carry-forward (lượt mới vẫn quét sạch); nó để người dùng tra lại bằng chứng của báo cáo cũ
     và để không phải đọc lại JD khi họ hỏi về một tin trong vòng vài ngày.
   - Chuyển toàn bộ `runs/<run_id_cũ>/` sang `runs/_archive/<run_id_cũ>/` (di chuyển, không
     xoá nội dung file — đặc biệt giữ nguyên `outputs/human-ok/`).
   - **KHÔNG đụng vào** `profile.yml` (trừ khi người dùng gửi CV — `SKILL.md §0.2`) và `runs/state/confirmations.yml` — xem `schema/run-state.md`.
3. `run_mode = full` là hệ quả tự nhiên của việc dọn sạch — vẫn phải nói rõ trong log/task list
   là "đã dọn kết quả lần chạy trước, bắt đầu quét mới sạch" để người dùng không hiểu lầm là hệ
   thống quên carry-forward (xem `constraints/budget.yml` — ép mode phải ghi log lý do).
4. `incremental` chỉ còn dùng khi người dùng **chủ động nói rõ** muốn tiếp tục/không muốn dọn.
   Carry-forward **trong cùng một lần chạy** (giữa 3 đợt, xem mục dưới) không đổi — chỉ khác là
   phạm vi carry-forward giờ chỉ còn trong nội bộ một lần chạy, không kéo dài qua nhiều lần gọi
   khác nhau nữa.

## Ba đợt (loop) trong MỘT lần chạy

Khác với tài liệu tham chiếu (nơi "chạy lại lần hai" là một invocation riêng, cách nhau
hàng tuần), ở đây 3 đợt nối tiếp nhau trong cùng một lần bạn yêu cầu — mục tiêu là quét rộng
nhanh, không phải đo tiến độ dài hạn:

| Đợt 1 | Đợt 2 | Đợt 3 |
|---|---|---|
| `itviec`, `topcv`, `indeed`, `vietnamworks` | Thêm `linkedin`, `social`. Carry-forward đợt 1 theo `content_hash` | Quét bù: domain×nguồn có `jobs_new` thấp hoặc `fetch_status=partial/blocked/stale_cache` ở 2 đợt trước, **cộng nguồn `careers`** (xác minh tin `stale_cache` và tin `match_confidence ≥ 75` không ghi hạn — xem SKILL.md §2 "Nguồn careers") |

3 metric tiến độ định nghĩa ở `observability/metrics.md`.

## Resume cấp ô — khi một đợt bị ngắt giữa chừng (MỚI)

Mục "Dọn kết quả cũ" ở trên trả lời "có resume hay không" ở cấp **lần chạy** (giữ hay xoá
`job-store.json`). Mục này trả lời câu hỏi hẹp hơn, xảy ra thường xuyên hơn: **trong một đợt
đang resume, ô domain×source nào đã xong, ô nào chạy dở?** Không có `cell-status.json`
(`schema/run-state.md`), `intake` không có cách nào phân biệt "ô này chưa từng chạy" với "ô
này đã mở trang, tốn token, rồi bị ngắt trước khi ghi xong" — dễ dẫn tới bỏ sót ô hoặc quét
trùng.

Khi người dùng xác nhận resume đúng `run_id` cũ (bước 1 ở mục trên):

1. `intake` đọc `runs/<run_id>/cell-status.json` của đợt đang dở (`loop` ghi trong file).
2. Ô `done` → bỏ qua, không giao lại cho `source_worker`.
3. Ô `running` → **bắt buộc chạy lại từ đầu ô đó**, dù có thể `source_worker` đã đọc được một
   phần trang trước khi bị ngắt. Không carry-forward một phần một ô dở dang — không có cách
   nào biết phần đã đọc có đầy đủ/còn đúng hay không mà không mở lại.
4. Ô `failed` → thử lại một lần ở đợt này, trừ khi ô đó đã `failed` liên tiếp đủ 3 đợt (khi đó
   áp dụng `failure_policies/per-node.md` — ghi vào "Việc chưa xong", ngừng thử).
5. Ô `pending` → chạy bình thường theo thứ tự dự kiến của đợt.

Đây là cơ chế **bổ sung**, không thay `doc-fingerprints.json`/`job-store.json`: hai file đó
vẫn dùng để dedupe theo JD (`content_hash`) như trước — `cell-status.json` chỉ trả lời "ô nào
đã giao việc", không biết nội dung JD là gì.

## Nếu người dùng chưa có file trên trong thư mục kết nối

Tạo mới từ `assets/*.template.yml` và nói rõ đã tạo ở đâu — đừng âm thầm tạo trong một thư mục
khác họ không biết.
