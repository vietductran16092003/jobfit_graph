# docs/location-taxonomy.md — Phương pháp luận phân loại địa lý

Lớp **2 · Phương pháp luận** của jobfit-graph (tương ứng `doc-taxonomy.md` trong tài liệu
tham chiếu SA-KT-01 §2). File này trả lời: "chấm `location_in_scope` theo tiêu chuẩn nào?" —
tách khỏi `graph-spec.md` để domain/nguồn/node contract ở đó không bị pha loãng bởi chi tiết
phân loại địa lý.

Nguồn sự thật kiến trúc vẫn là `graph-spec.md`; file này diễn giải và chi tiết hoá cách áp
dụng `location_scope`, không tự đặt quy tắc mới.

## 1. Hai thành phố neo, một bán kính ước lượng

```yaml
location_scope:
  anchor_cities: [Hà Nội, Đà Nẵng]
  radius_km: 100          # ước lượng, không tính bằng toạ độ chính xác
  near_ha_noi:  [Hà Nội, Hưng Yên, Bắc Ninh, Vĩnh Phúc, Hải Dương, Hà Nam]
  near_da_nang: [Đà Nẵng, Quảng Nam, Thừa Thiên Huế, Quảng Ngãi]
```

Danh sách tỉnh lân cận là **gợi ý phân loại**, không phải danh sách tuyệt đối. Nếu địa điểm
JD ghi một huyện/tỉnh không có trong danh sách, dùng hiểu biết địa lý thông thường để ước
lượng khoảng cách tới Hà Nội hoặc Đà Nẵng; không chắc thì để `location_in_scope = null`
(đừng đoán liều — xem `failure_policies/per-node.md`).

## 2. Ba nhánh quyết định — dừng ở nhánh đầu tiên khớp

| # | Điều kiện | `location_in_scope` | Ghi chú |
|---|---|---|---|
| 1 | `work_mode = remote` không giới hạn theo vùng (vd "remote toàn quốc") | `true` | Giữ bất kể địa chỉ công ty ở đâu; ghi chú "remote" |
| 2 | `location`/`full_address` nằm ở Hà Nội, Đà Nẵng, hoặc một tỉnh trong `near_ha_noi`/`near_da_nang` | `true` | |
| 3 | `location`/`full_address` rõ ràng là một tỉnh/thành khác, không phải remote | `false` | Bị loại khỏi bảng xếp hạng chính — xem `verifiers/README.md` |
| — | Không đủ thông tin để xác định (JD không ghi địa điểm, hoặc ghi mơ hồ) | `null` | KHÔNG suy đoán — xem `unknown_policy` |

## 3. Vì sao tách lớp này khỏi domain/nguồn

Domain (`devops`, `ux_ui`...) và nguồn (`itviec`, `indeed`...) là **danh mục cố định, đã biết
trước** — đúng tinh thần "đặc tả cốt lõi" của `graph-spec.md`. Phân loại địa lý thì khác: nó
là một **phép suy luận có bậc thang** (remote → khớp danh sách → rõ ràng khác vùng → không
rõ), càng giống cách `doc-taxonomy.md` phân loại `doc_kind`/ngưỡng quá hạn trong tài liệu
tham chiếu hơn là một danh mục tĩnh. Gộp nó vào `graph-spec.md §2` sẽ làm mục "domain/nguồn"
— vốn hiếm khi đổi — bị pha loãng bởi một quy tắc suy luận có thể cần tinh chỉnh riêng.

## 4. Muốn đổi phạm vi địa lý thì sửa ở đây

Thêm thành phố neo thứ ba, đổi bán kính, hoặc sửa danh sách tỉnh lân cận: sửa file này, KHÔNG
sửa `SKILL.md` hay code trích xuất. `data_quality_verifier` (xem `SKILL.md` phần trích xuất)
chỉ cần đọc quy tắc mới nhất ở đây.
