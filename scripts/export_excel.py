#!/usr/bin/env python3
"""
export_excel.py — jobfit-graph

Xuất báo cáo Excel từ dữ liệu đã qua report_verifier (graph-spec.md §10). Việc định dạng
là của code, không phải model — Claude không tự đoán cột hay tự làm tròn số liệu.

Input: một file JSON --data theo cấu trúc:
{
  "run_id": "...",
  "search_keyword": "devops hà nội",   # MỚI 28/10/2026 — từ khoá người dùng gõ khi gọi skill; dùng đặt tên file
  "scan_date": "2026-10-28",          # MỚI 28/10/2026 — ngày quét (YYYY-MM-DD); dùng đặt tên file + so hạn nộp
  "domains_scanned": ["devops", ...],  # MỚI 28/10/2026 — chỉ dùng làm tên file dự phòng khi search_keyword rỗng
  "anchors": { "jobs_found": N, "jobs_readable": N, "jd_completeness_pct": ..,
               "jobs_excluded_by_location": N, ... },
  "jobs": [
    {"source":.., "domain":.., "title":.., "company":..,
     "location":.., "full_address":..,           # full_address: địa chỉ chi tiết nếu JD có ghi, "" nếu không
     "salary":.., "work_mode":..,
     "posted_date":.., "deadline_date":..,       # "" nếu JD không ghi. application_start_date (nếu có) bị bỏ qua — không còn cột này (28/10/2026)
     "fetch_status":.., "jd_url":..,
     "expired_suspect": true | false | null,   # true → BỊ LOẠI khỏi bảng (28/10/2026); null = JD không ghi hạn, vẫn giữ
     "location_in_scope": true | false | null, # xem graph-spec.md §2b; false bị lọc khỏi bảng chính
     "match_confidence": 0-100 | null, "opportunity_score": number | null,
     "skills_matched": ["..."], "skills_missing": ["..."]}, ...
  ],
  "skill_gaps": [...],   # TUỲ CHỌN từ 28/10/2026 — script tự tính + gộp từ skills_matched/skills_missing
                         # của từng tin (docs/skill-taxonomy.yml); chỉ dùng khi tin không có hai danh sách đó
  "pending_questions": [{"domain":.., "asked_for":.., "related_job_titles": ["..."]}, ...]
}

Tên file (28/10/2026): `<từ-khoá-không-dấu>_<YYYY-MM-DD>.xlsx`, ví dụ `devops-ha-noi_2026-10-28.xlsx`.
Dùng --out-dir để script tự đặt tên (khuyến nghị); --out vẫn nhận đường dẫn đầy đủ nếu cần.
Trùng tên trong cùng thư mục → thêm hậu tố `_2`, `_3`... (không ghi đè báo cáo cũ).

Sau khi script chạy xong PHẢI recalc bằng scripts/recalc.py của skill xlsx (xem SKILL.md) —
script này chỉ viết công thức dạng chuỗi, chưa có giá trị cache.
"""
import argparse
import json
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

# ---- Bảng màu trung tính (28/10/2026, giảm độ rực theo yêu cầu) ----------------------------
# Gần như toàn trắng/xám; CHỈ giữ màu ở chỗ cần chú ý: Mức ưu tiên, hạn nộp ≤7 ngày, "Còn hạn".
# Mọi cặp chữ/nền đạt tương phản ≥ 4.5:1 (WCAG AA). Màu không bao giờ là tín hiệu duy nhất: nhãn
# nào có màu cũng có ký hiệu + chữ đi kèm (▲ Cao, ✓ Còn hạn...).
FONT_NAME = "Arial"
INK = "1E293B"          # header bảng — slate-800
SLATE = "334155"        # banner + tiêu đề mục — slate-700
LINK = "1D4ED8"         # màu link duy nhất
WHITE = "FFFFFF"
ZEBRA = "F8FAFC"        # dòng xen màu xám rất nhạt
SOFT = "F1F5F9"         # nền chip / dòng nhóm
LINE = "CBD5E1"
MUTED = "475569"
BAR = "93A8C4"          # data bar xám-xanh
CHART_NEUTRAL = "7C93B0"

DOMAIN_LABELS = {"devops": "DevOps", "devsecops": "DevSecOps", "it_support": "IT Support",
                 "it_helpdesk": "IT Helpdesk", "ux_ui": "UX/UI"}
PILL = {                # mức ưu tiên → (nền nhạt, chữ đậm cùng tông, nhãn có ký hiệu, màu cột biểu đồ)
    "Cao":             ("DCFCE7", "166534", "▲ Cao", "5B8C6A"),
    "Trung bình":      ("FEF3C7", "92400E", "● Trung bình", "A67C2E"),
    "Thấp":            ("FEE2E2", "991B1B", "▼ Thấp", "B5615C"),
    "Chưa đủ dữ liệu": (SOFT, MUTED, "○ Chưa đủ dữ liệu", "7C8A9E"),
}
PRIORITY_ORDER = {"Cao": 0, "Trung bình": 1, "Thấp": 2, "Chưa đủ dữ liệu": 3}
CONF_FORMAT = '[>=0.8]0%" · Cao";[>=0.5]0%" · Vừa";0%" · Thấp"'   # số thật (để vẽ data bar) + nhãn
DEADLINE_SOON_DAYS = 7
DEADLINE_SOON = ("FFEDD5", "9A3412")

HEADER_FONT = Font(name=FONT_NAME, bold=True, color=WHITE, size=10)
SECTION_FONT = Font(name=FONT_NAME, bold=True, size=11, color=SLATE)
NOTE_FONT = Font(name=FONT_NAME, italic=True, size=9, color="64748B")
BODY_FONT = Font(name=FONT_NAME, size=10, color="1E293B")
THIN = Side(style="thin", color="E2E8F0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def fill(hex_color):
    return PatternFill(start_color=hex_color, end_color=hex_color, fill_type="solid")


def banner(ws, row, first_col, last_col, text, size=11, height=26, bold=True):
    """Một dải tiêu đề nền xám than (slate), chữ trắng, trải hết chiều ngang."""
    ws.merge_cells(start_row=row, start_column=first_col, end_row=row, end_column=last_col)
    for c in range(first_col, last_col + 1):
        ws.cell(row=row, column=c).fill = fill(SLATE)
    cell = ws.cell(row=row, column=first_col, value=text)
    cell.font = Font(name=FONT_NAME, bold=bold, size=size, color=WHITE)
    cell.alignment = Alignment(vertical="center", horizontal="left", indent=1)
    ws.row_dimensions[row].height = height


def style_header_row(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = fill(INK)
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(left=Side(style="thin", color="475569"), right=Side(style="thin", color="475569"))


def pill(cell, bg, fg, text=None, size=10):
    if text is not None:
        cell.value = text
    cell.fill = fill(bg)
    cell.font = Font(name=FONT_NAME, size=size, bold=True, color=fg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def domain_pill(cell, domain):
    """Domain là chữ thường, không nền (bản trung tính) — giữ tên hàm cho gọn chỗ gọi."""
    cell.value = domain_label(domain)
    cell.font = Font(name=FONT_NAME, size=10, color=MUTED)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def domain_label(domain):
    return DOMAIN_LABELS.get(str(domain), str(domain or ""))


def autosize(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def add_table(ws, name, header_row, ncols):
    """Excel Table để có nút lọc/sắp. Dòng xen màu tự tô bằng tay (ZEBRA) cho đồng nhất mọi
    trình xem, nên tắt stripes của Table. Bỏ qua nếu không có dòng nào — Table rỗng làm Excel báo lỗi."""
    if ws.max_row <= header_row:
        return
    ref = f"A{header_row}:{get_column_letter(ncols)}{ws.max_row}"
    t = Table(displayName=name, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False, showColumnStripes=False)
    ws.add_table(t)


def clean_labels():
    """Nhãn trên cột chỉ hiện con số — không kèm tên series/danh mục/ô màu chú giải."""
    lb = DataLabelList()
    lb.showVal = True
    lb.showSerName = False
    lb.showCatName = False
    lb.showLegendKey = False
    lb.showPercent = False
    return lb


def data_bar(ws, ref, color):
    ws.conditional_formatting.add(ref, DataBarRule(start_type="num", start_value=0, end_type="num",
                                                   end_value=1, color=color, showValue=True))


def row_height_for(texts_and_widths, base=18, line=13):
    """Ước lượng chiều cao dòng cho các ô wrap text — tránh chữ bị cắt mất khi cố định 30pt."""
    lines = 1
    for text, width in texts_and_widths:
        if not text:
            continue
        chars_per_line = max(int(width * 1.1), 1)
        lines = max(lines, -(-len(str(text)) // chars_per_line))
    return max(base, min(lines * line + 6, 120))


def parse_date(value):
    """Nhận YYYY-MM-DD hoặc DD/MM/YYYY (định dạng thường gặp ở trang tuyển dụng VN).
    Không đọc được → None, KHÔNG đoán."""
    if not value:
        return None
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def show_date(value) -> str:
    """Hiện ngày thống nhất dd/mm/yyyy; không đọc được thì giữ nguyên chữ gốc (không đoán)."""
    d = parse_date(value)
    return d.strftime("%d/%m/%Y") if d else (value or "")


def slugify(text: str) -> str:
    """'DevOps Hà Nội' → 'devops-ha-noi'. Bỏ dấu để tên file mở được trên mọi hệ điều hành."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text[:60].strip("-")


def output_filename(data: dict) -> str:
    keyword = slugify(data.get("search_keyword") or "")
    if not keyword:
        keyword = slugify("-".join(data.get("domains_scanned") or [])) or "jobfit"
    scan = parse_date(data.get("scan_date")) or date.today()
    return f"{keyword}_{scan.isoformat()}.xlsx"


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    i = 2
    while True:
        candidate = path.with_name(f"{path.stem}_{i}{path.suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def advice_for(job: dict) -> str:
    """Nhãn cố định theo graph-spec.md §7b — dừng ở luật đầu tiên khớp. KHÔNG phải một mô hình
    xếp hạng thứ ba (không cộng/nhân số), và không bao giờ nói "nên học X" (frozen rule #8)."""
    expired = job.get("expired_suspect")
    conf = job.get("match_confidence")
    missing = job.get("skills_missing") or []

    if expired is True:
        return "Tin có thể đã hết hạn — xác minh lại trước khi apply"
    if conf is None:
        return "Chưa đủ bằng chứng để đánh giá — bổ sung profile.yml hoặc trả lời câu hỏi ở sheet Cần bạn xác nhận"
    if len(missing) == 0 and conf >= 80:
        return "Khớp tốt — nên ưu tiên apply"
    if 1 <= len(missing) <= 2:
        return f"Khá phù hợp — hồ sơ chưa thể hiện: {', '.join(missing)}; chuẩn bị trả lời khi phỏng vấn"
    if len(missing) >= 3:
        return "Hồ sơ chưa thể hiện khá nhiều yêu cầu — bổ sung profile.yml hoặc trả lời sheet Cần bạn xác nhận trước khi apply"
    return "Cân nhắc thêm — xem chi tiết ở sheet Tổng quan"


def conf_label(conf) -> str:
    """Nhãn dễ đọc cho match_confidence — graph-spec.md §7. Số % gốc vẫn hiện kèm nhãn."""
    if conf is None:
        return "Không rõ"
    if conf >= 80:
        return "Cao"
    if conf >= 50:
        return "Vừa"
    return "Thấp"


def priority_tier_for(job: dict) -> str:
    """Nhãn "Mức ưu tiên" dễ hiểu thay số opportunity_score thô — graph-spec.md §7 bảng
    gain×effort. gain ước lượng từ tỷ lệ skills_matched/(matched+missing); effort ước lượng
    từ số skills_missing. Nếu match_confidence=null → luôn "Chưa đủ dữ liệu", không đoán."""
    conf = job.get("match_confidence")
    if conf is None:
        return "Chưa đủ dữ liệu"
    matched = job.get("skills_matched") or []
    missing = job.get("skills_missing") or []
    total = len(matched) + len(missing)
    gain_ratio = (len(matched) / total) if total else 1.0
    gain = "cao" if gain_ratio >= 0.8 else ("vua" if gain_ratio >= 0.5 else "thap")
    n_missing = len(missing)
    effort = "thap" if n_missing <= 1 else ("vua" if n_missing <= 3 else "cao")
    if effort == "cao" or gain == "thap":
        return "Thấp"
    if gain == "cao" and effort == "thap":
        return "Cao"
    return "Trung bình"


def assessment_for(job: dict) -> str:
    """Câu đánh giá tổng quan (hiện trạng), sinh từ mẫu cố định — graph-spec.md §7c. Khác
    `advice_for` (nên làm gì tiếp): đây chỉ mô tả khớp bao nhiêu / thiếu gì / tin cậy ra sao."""
    matched = job.get("skills_matched") or []
    missing = job.get("skills_missing") or []
    total = len(matched) + len(missing)
    conf = job.get("match_confidence")
    label = conf_label(conf)

    parts = []
    if total:
        parts.append(f"Khớp {len(matched)}/{total} yêu cầu đã nêu.")
    else:
        parts.append("Chưa có đủ dữ liệu yêu cầu để so khớp.")
    parts.append(f"Độ tin cậy đánh giá: {label} ({conf}%)." if conf is not None else f"Độ tin cậy đánh giá: {label}.")
    if missing:
        parts.append(f"Chưa thể hiện trong hồ sơ: {', '.join(missing)}.")
    if job.get("expired_suspect") is True:
        parts.append("Tin có thể đã hết hạn.")
    return " ".join(parts)


TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "docs" / "skill-taxonomy.yml"
OTHER_GROUP = "Khác"


def skill_key(name: str) -> str:
    """Khoá so khớp: bỏ dấu, hoa/thường, khoảng trắng, gạch/chấm — 'GitLab-CI' == 'gitlab ci'."""
    return slugify(str(name)).replace("-", " ").strip()


def load_taxonomy(path: Path = TAXONOMY_PATH):
    """Trả (alias_key→tên chuẩn, tên chuẩn→nhóm, cảnh báo|None). Thiếu file/PyYAML thì vẫn chạy
    (chỉ gộp hoa/thường/dấu + domain) nhưng TRẢ cảnh báo để in ra — không im lặng bỏ qua."""
    try:
        import yaml
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001 — mọi lỗi đều phải hiện ra, không chỉ FileNotFound
        return {}, {}, f"Không đọc được {path.name} ({e}) — chỉ gộp theo hoa/thường/dấu và domain"
    alias_map, group_of = {}, {}
    for canon, alts in (data.get("aliases") or {}).items():
        for name in [canon] + list(alts or []):
            alias_map[skill_key(name)] = canon
    for group, members in (data.get("groups") or {}).items():
        for canon in members or []:
            group_of[canon] = group
    return alias_map, group_of, None


def aggregate_skill_gaps(jobs, fallback_gaps, alias_map, group_of):
    """Gộp 3 mức (docs/skill-taxonomy.yml): alias → tên chuẩn, tên chuẩn → nhóm, nhiều domain →
    một dòng. Đếm theo SỐ TIN KHÁC NHAU (một tin cần cả AWS lẫn Azure chỉ tính 1 lần ở dòng
    nhóm Cloud). Nhóm 'đã khớp' = tin không thiếu kỹ năng nào của nhóm mà tin đó yêu cầu.

    Nguồn: skills_matched/skills_missing của các tin trong bảng. Nếu không tin nào có hai danh
    sách này thì dùng skill_gaps đầu vào (cộng dồn — khi đó dòng nhóm có thể đếm trùng tin)."""
    def canon(name):
        return alias_map.get(skill_key(name), str(name).strip())

    skills = {}  # canon → {"variants": set, "domains": set, "req": set(job_idx), "miss": set(job_idx)}
    have_lists = any((j.get("skills_matched") or j.get("skills_missing")) for j in jobs)
    if not jobs:
        return [], "jobs"   # bảng rỗng → không có khoảng trống nào để báo, không rơi về skill_gaps
    if have_lists:
        source = "jobs"
        for idx, job in enumerate(jobs):
            for status, names in (("ok", job.get("skills_matched") or []), ("miss", job.get("skills_missing") or [])):
                for raw in names:
                    c = canon(raw)
                    e = skills.setdefault(c, {"variants": set(), "domains": set(), "req": set(), "miss": set(), "req_n": 0, "match_n": 0})
                    e["variants"].add(str(raw).strip())
                    if job.get("domain"):
                        e["domains"].add(job["domain"])
                    e["req"].add(idx)
                    if status == "miss":
                        e["miss"].add(idx)
        for e in skills.values():
            e["req_n"] = len(e["req"])
            e["match_n"] = len(e["req"] - e["miss"])
    else:
        source = "skill_gaps"
        for g in fallback_gaps:
            c = canon(g.get("skill", ""))
            e = skills.setdefault(c, {"variants": set(), "domains": set(), "req": set(), "miss": set(), "req_n": 0, "match_n": 0})
            e["variants"].add(str(g.get("skill", "")).strip())
            if g.get("domain"):
                e["domains"].add(g["domain"])
            e["req_n"] += g.get("jobs_requiring", 0) or 0
            e["match_n"] += g.get("jobs_matched", 0) or 0

    groups = {}
    for c, e in skills.items():
        groups.setdefault(group_of.get(c, OTHER_GROUP), []).append((c, e))

    result = []
    for gname, members in groups.items():
        members.sort(key=lambda ce: (-(ce[1]["req_n"] - ce[1]["match_n"]), -ce[1]["req_n"], ce[0].lower()))
        if source == "jobs":
            req = set().union(*(e["req"] for _, e in members))
            miss = set().union(*(e["miss"] for _, e in members))
            g_req, g_match = len(req), len(req - miss)
        else:
            g_req = sum(e["req_n"] for _, e in members)
            g_match = sum(e["match_n"] for _, e in members)
        result.append({
            "group": gname, "req": g_req, "match": g_match,
            "domains": sorted(set().union(*(e["domains"] for _, e in members))),
            "skills": [{
                "skill": c,
                "variants": sorted(v for v in e["variants"] if v and skill_key(v) != skill_key(c)),  # bỏ biến thể chỉ khác hoa/thường/dấu
                "domains": sorted(e["domains"]),
                "req": e["req_n"], "match": e["match_n"],
            } for c, e in members],
        })
    # nhóm thiếu nhiều nhất lên đầu; "Khác" luôn cuối
    result.sort(key=lambda g: (g["group"] == OTHER_GROUP, -(g["req"] - g["match"]), -g["req"]))
    return result, source


def sort_key(job: dict):
    """Sắp sẵn: Mức ưu tiên (Cao → Chưa đủ dữ liệu), rồi Độ tin cậy giảm dần, rồi hạn nộp gần trước."""
    conf = job.get("match_confidence")
    deadline = parse_date(job.get("deadline_date"))
    return (
        PRIORITY_ORDER.get(priority_tier_for(job), 9),
        -(conf if conf is not None else -1),
        deadline or date.max,
    )


def draw_card(ws, top, left, value, label, caption, color=None):
    """Thẻ KPI trung tính: nền trắng, viền xám, vạch xám đậm bên trái, số đen. Chiếm 2 cột × 3 dòng.
    `color` bỏ qua (giữ tham số để gọi cũ không vỡ)."""
    edge = Side(style="thin", color=LINE)
    for r in range(top, top + 3):
        ws.merge_cells(start_row=r, start_column=left, end_row=r, end_column=left + 1)
        for c in (left, left + 1):
            cell = ws.cell(row=r, column=c)
            cell.fill = fill(WHITE)
            cell.border = Border(
                left=Side(style="thick", color="94A3B8") if c == left else None,
                right=edge if c == left + 1 else None,
                top=edge if r == top else None,
                bottom=edge if r == top + 2 else None,
            )
    v = ws.cell(row=top, column=left, value=value)
    v.font = Font(name=FONT_NAME, bold=True, size=22, color="0F172A")
    v.alignment = Alignment(horizontal="left", vertical="bottom", indent=1)
    lab = ws.cell(row=top + 1, column=left, value=label)
    lab.font = Font(name=FONT_NAME, bold=True, size=10, color=SLATE)
    lab.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    cap = ws.cell(row=top + 2, column=left, value=caption)
    cap.font = Font(name=FONT_NAME, italic=True, size=8, color="64748B")
    cap.alignment = Alignment(horizontal="left", vertical="top", indent=1, wrap_text=True)


def build(data: dict, out_path: str):
    wb = Workbook()
    warnings = []
    scan = parse_date(data.get("scan_date")) or date.today()

    all_jobs = data.get("jobs", [])
    excluded_by_location = [j for j in all_jobs if j.get("location_in_scope") is False]
    # Tin có bằng chứng hết hạn (expired_suspect = true) không vào bảng. Tin không ghi hạn (null)
    # vẫn giữ — "không ghi hạn" không phải "hết hạn" (failure_policies/per-node.md §2).
    excluded_expired = [j for j in all_jobs
                        if j.get("location_in_scope") is not False and j.get("expired_suspect") is True]
    # MỚI 15/12/2026 — JD chỉ đọc được từ bản lưu cũ (stale_cache) hoặc đọc dở (partial/
    # blocked_by_site) KHÔNG được vào bảng xếp hạng: verifiers/README.md check #2 đòi
    # fetch_status = ok. Trước đây script không tự lọc nên 2 tin đã đóng lọt vào bảng với độ
    # tin cậy 88% (sự cố run 2026-12-14-r01).
    excluded_unreadable = [j for j in all_jobs
                           if j.get("location_in_scope") is not False
                           and j.get("expired_suspect") is not True
                           and j.get("fetch_status", "ok") != "ok"]
    readable_jobs = [j for j in all_jobs
                     if j.get("location_in_scope") is not False
                     and j.get("expired_suspect") is not True
                     and j.get("fetch_status", "ok") == "ok"]
    # MỚI 15/12/2026 — người dùng chỉ muốn làm việc với tin CÒN HẠN. Tin không ghi hạn
    # (expired_suspect = null) không bị vứt đi (nó không phải tin hết hạn) mà tách sang sheet
    # "Chưa rõ hạn": bảng chính chỉ còn tin có bằng chứng còn hạn. Xem SKILL.md §4.
    table_jobs = [j for j in readable_jobs if j.get("expired_suspect") is False]
    unknown_jobs = [j for j in readable_jobs if j.get("expired_suspect") is None]
    table_jobs.sort(key=sort_key)
    unknown_jobs.sort(key=sort_key)

    anchors = data.get("anchors", {})
    n_excluded_loc = anchors.get("jobs_excluded_by_location", len(excluded_by_location))
    n_excluded_exp = anchors.get("jobs_excluded_expired", len(excluded_expired))
    n_excluded_unread = len(excluded_unreadable)
    if n_excluded_unread:
        by_status = {}
        for j in excluded_unreadable:
            by_status[j.get("fetch_status")] = by_status.get(j.get("fetch_status"), 0) + 1
        warnings.append(
            "Loại khỏi bảng do JD không đọc được đầy đủ: "
            + ", ".join(f"{k}={v}" for k, v in sorted(by_status.items()))
            + " — xem failure_policies/per-node.md §2b")

    alias_map, group_of, tax_warning = load_taxonomy()
    gap_groups, gap_source = aggregate_skill_gaps(table_jobs, data.get("skill_gaps", []), alias_map, group_of)
    if tax_warning:
        warnings.append(tax_warning)
    if gap_source == "skill_gaps" and data.get("skill_gaps"):
        warnings.append("Tin không có skills_matched/skills_missing — sheet Khoảng trống kỹ năng dùng skill_gaps đầu vào, dòng nhóm có thể đếm trùng tin")

    kw = data.get("search_keyword") or "(không có từ khoá — quét theo domain)"

    # ==== Sheet 1: Tổng quan — dashboard =======================================================
    ws = wb.active
    ws.title = "Tổng quan"
    ws.sheet_view.showGridLines = False
    autosize(ws, [2, 15, 15, 2, 15, 15, 2, 15, 15, 2, 15, 15, 12])
    LAST = 13

    banner(ws, 1, 1, LAST, "JOBFIT GRAPH  ·  Báo cáo phù hợp công việc", size=20, height=40)
    banner(ws, 2, 1, LAST, f"Từ khoá: {kw}     ·     Ngày quét: {scan.strftime('%d/%m/%Y')}     ·     run_id: {data.get('run_id', '')}",
           size=10, height=22, bold=False)

    def pct(v):
        return f"{v}%" if isinstance(v, (int, float)) else (v if v is not None else "N/A")

    # -- 6 anchor + tin trong bảng (frozen rule #4: luôn ở đầu báo cáo) --
    ws.cell(row=4, column=2, value="6 ANCHOR").font = SECTION_FONT
    row1 = [
        (anchors.get("jobs_found", "N/A"), "Tin tìm thấy", "Jobs_Found · cộng dồn qua các đợt", "2563EB"),
        (anchors.get("jobs_readable", "N/A"), "Tin đọc được", "Jobs_Readable · không bị chặn/lỗi", "0E7490"),
        (pct(anchors.get("jd_completeness_pct", "N/A")), "JD đủ thông tin", "JD_Completeness", "7C3AED"),
        (pct(anchors.get("evidence_readiness_pct", "N/A")), "Có bằng chứng", "Evidence_Readiness", "BE185D"),
    ]
    row2 = [
        (anchors.get("fit_coverage", "N/A"), "Đã chấm đủ 3 trục", "Fit_Coverage", "4338CA"),
        (n_excluded_loc, "Loại theo địa lý", "Ngoài Hà Nội/Đà Nẵng/~100km/remote", MUTED),
        (n_excluded_exp, "Loại do hết hạn", "Đã đóng hoặc quá hạn nộp", "DC2626"),
        (n_excluded_unread, "Loại do JD không đọc được", "Bản lưu cũ / đọc dở / bị chặn", "DC2626"),
        (len(unknown_jobs), "Chưa rõ hạn", "JD không ghi hạn — xem sheet riêng", MUTED),
        ("=COUNTA('Tin còn hạn'!A3:A9999)", "Tin trong bảng", "Chỉ tin có hạn và còn hạn", "15803D"),
    ]
    for top, cards in ((5, row1), (9, row2)):
        for i, (v, lab, cap, color) in enumerate(cards):
            draw_card(ws, top, 2 + i * 3, v, lab, cap, color)
        ws.row_dimensions[top].height = 36
        ws.row_dimensions[top + 1].height = 18
        ws.row_dimensions[top + 2].height = 16

    # -- 3 metric tiến độ (frozen rule #4) — dạng chip --
    r = 13
    ws.cell(row=r, column=2, value="3 METRIC TIẾN ĐỘ ĐỢT NÀY  (chỉ có nghĩa từ đợt 2)").font = SECTION_FONT
    loop = anchors.get("loop_metrics", {})
    r += 1
    for i, (label, key) in enumerate([("Jobs mới đợt này", "jobs_new"),
                                      ("Jobs carry-forward", "jobs_carried"),
                                      ("Read Coverage Delta", "read_coverage_delta")]):
        col = 2 + i * 3
        val = loop.get(key)
        ws.merge_cells(start_row=r, start_column=col, end_row=r, end_column=col + 1)
        c = ws.cell(row=r, column=col, value=f"{label}:  {val if val is not None else 'null (chưa có đợt trước)'}")
        c.fill = fill(SOFT)
        c.font = Font(name=FONT_NAME, size=10, bold=True, color=SLATE)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=r, column=col + 1).fill = fill(SOFT)
    ws.row_dimensions[r].height = 24

    # -- Phân bố theo mức ưu tiên — pill lớn, đếm bằng công thức trên cột N --
    r += 2
    ws.cell(row=r, column=2, value="PHÂN BỐ THEO MỨC ƯU TIÊN").font = SECTION_FONT
    r += 1
    for i, tier in enumerate(["Cao", "Trung bình", "Thấp", "Chưa đủ dữ liệu"]):
        bg, fg, label, _ = PILL[tier]
        col = 2 + i * 3
        for rr in (r, r + 1):
            ws.merge_cells(start_row=rr, start_column=col, end_row=rr, end_column=col + 1)
            ws.cell(row=rr, column=col + 1).fill = fill(bg)
        c = ws.cell(row=r, column=col, value=f"=COUNTIF('Tin còn hạn'!N3:N9999,\"{label}\")")
        pill(c, bg, fg, size=20)
        pill(ws.cell(row=r + 1, column=col), bg, fg, label, size=10)
    ws.row_dimensions[r].height = 34
    ws.row_dimensions[r + 1].height = 20

    # -- Top 3 nên apply trước --
    r += 3
    ws.cell(row=r, column=2, value="NÊN APPLY TRƯỚC  ·  Top 3").font = SECTION_FONT
    r += 1
    top3 = [j for j in table_jobs if priority_tier_for(j) != "Chưa đủ dữ liệu"][:3]
    if not top3:
        ws.cell(row=r, column=2, value="Chưa có tin nào đủ dữ liệu để xếp hạng — xem sheet 'Cần bạn xác nhận'.").font = NOTE_FONT
        r += 1
    else:
        heads = [(2, 2, "#"), (3, 7, "Vị trí · Công ty"), (8, 8, "Domain"), (9, 9, "Độ tin cậy"),
                 (11, 11, "Mức ưu tiên"), (12, 12, "Hạn nộp"), (13, 13, "")]
        for c1, c2, h in heads:
            if c2 > c1:
                ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
            hc = ws.cell(row=r, column=c1, value=h)
            hc.font = Font(name=FONT_NAME, size=9, bold=True, color="64748B")
            hc.alignment = Alignment(horizontal="center" if c1 != 3 else "left", vertical="center")
        ws.merge_cells(start_row=r, start_column=9, end_row=r, end_column=10)
        r += 1
        first_top = r
        for rank, job in enumerate(top3, start=1):
            rc = ws.cell(row=r, column=2, value=rank)
            pill(rc, SOFT, SLATE, size=14)
            ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=7)
            tc = ws.cell(row=r, column=3, value=f"{job.get('title', '')}  ·  {job.get('company', '')}")
            tc.font = Font(name=FONT_NAME, size=11, bold=True, color="1F2937")
            tc.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
            domain_pill(ws.cell(row=r, column=8), job.get("domain"))
            ws.merge_cells(start_row=r, start_column=9, end_row=r, end_column=10)
            conf = job.get("match_confidence")
            cc = ws.cell(row=r, column=9, value=conf / 100 if conf is not None else "○ Không rõ")
            cc.number_format = CONF_FORMAT
            cc.font = Font(name=FONT_NAME, size=10, bold=True, color="1F2937")
            cc.alignment = Alignment(horizontal="center", vertical="center")
            bg, fg, label, _ = PILL[priority_tier_for(job)]
            pill(ws.cell(row=r, column=11), bg, fg, label)
            dc = ws.cell(row=r, column=12, value=show_date(job.get("deadline_date")) or "Không ghi")
            dc.font = BODY_FONT
            dc.alignment = Alignment(horizontal="center", vertical="center")
            if job.get("jd_url"):
                lc = ws.cell(row=r, column=13, value="Mở JD ↗")
                lc.hyperlink = job["jd_url"]
                lc.font = Font(name=FONT_NAME, size=10, bold=True, color=LINK, underline="single")
                lc.alignment = Alignment(horizontal="center", vertical="center")
            for c in range(3, 13):
                if c not in (8, 11):
                    ws.cell(row=r, column=c).fill = fill(ZEBRA if rank % 2 else WHITE)
            ws.row_dimensions[r].height = 30
            r += 1
        data_bar(ws, f"I{first_top}:I{r - 1}", BAR)

    # -- Biểu đồ (số liệu nằm ở sheet "Dữ liệu biểu đồ") --
    r += 1
    ws.cell(row=r, column=2, value="BIỂU ĐỒ").font = SECTION_FONT
    chart_row = r + 1

    # ==== Sheet 2: Tin còn hạn  (+ Sheet 2b: Chưa rõ hạn) ==============================================================
    ws2 = wb.create_sheet("Tin còn hạn")
    headers = ["Nguồn", "Domain", "Vị trí", "Công ty", "Địa điểm", "Địa chỉ đầy đủ", "Lương",
               "Hình thức", "Ngày đăng", "Hạn nộp", "Trạng thái đọc",
               "Còn hạn?", "Độ tin cậy", "Mức ưu tiên", "Đánh giá", "Lời khuyên",
               "Kỹ năng khớp", "Kỹ năng thiếu", "JD"]
    widths = [10, 13, 28, 20, 12, 28, 13, 11, 11, 12, 11, 16, 15, 19, 38, 34, 26, 26, 11]
    DEADLINE_COL, STILL_OPEN_COL, CONF_COL, PRIO_COL, LINK_COL = 10, 12, 13, 14, 19
    CENTERED_COLS = {1, 8, 9, 10, 11, 12, 13, LINK_COL}
    WRAP_COLS = {3, 4, 6, 15, 16, 17, 18}
    STILL_OPEN = {False: ("✓ Còn hạn", "166534"), None: ("◌ Không ghi hạn", MUTED)}

    def render_jobs(ws2, jobs, banner_text, table_name):
      """Dựng một sheet bảng tin. Dùng cho cả 'Tin còn hạn' và 'Chưa rõ hạn' (15/12/2026)."""
      banner(ws2, 1, 1, len(headers), banner_text, size=10, height=26)
      for i, h in enumerate(headers, start=1):
        ws2.cell(row=2, column=i, value=h)
      style_header_row(ws2, 2, len(headers))
      ws2.row_dimensions[2].height = 32

      for n, job in enumerate(jobs):
          expired = job.get("expired_suspect")  # chỉ còn False/None ở đây
          key = expired if expired is False else None
          conf = job.get("match_confidence")
          tier = priority_tier_for(job)
          row_values = [
              job.get("source", ""), domain_label(job.get("domain")), job.get("title", ""),
              job.get("company", ""), job.get("location", ""), job.get("full_address", ""),
              job.get("salary", ""), job.get("work_mode", ""),
              show_date(job.get("posted_date")), show_date(job.get("deadline_date")),
              job.get("fetch_status", ""),
              STILL_OPEN[key][0],
              conf / 100 if conf is not None else "○ Không rõ",
              PILL[tier][2],
              assessment_for(job), advice_for(job),
              ", ".join(job.get("skills_matched", [])), ", ".join(job.get("skills_missing", [])),
              "Mở JD ↗" if job.get("jd_url") else "",
          ]
          ws2.append(row_values)
          r_i = ws2.max_row
          row_fill = fill(ZEBRA) if n % 2 else fill(WHITE)

          for cell in ws2[r_i]:
              cell.font = BODY_FONT
              cell.border = BORDER
              cell.fill = row_fill
              if cell.column in WRAP_COLS:
                  cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
              elif cell.column in CENTERED_COLS:
                  cell.alignment = Alignment(vertical="center", horizontal="center")
              else:
                  cell.alignment = Alignment(vertical="center", horizontal="left")

          ws2.cell(row=r_i, column=3).font = Font(name=FONT_NAME, size=10, bold=True, color=INK)
          domain_pill(ws2.cell(row=r_i, column=2), job.get("domain"))
          ws2.cell(row=r_i, column=STILL_OPEN_COL).font = Font(name=FONT_NAME, size=10, bold=True, color=STILL_OPEN[key][1])
          cc = ws2.cell(row=r_i, column=CONF_COL)
          cc.number_format = CONF_FORMAT
          cc.font = Font(name=FONT_NAME, size=10, bold=True, color="1F2937")
          bg, fg, label, _ = PILL[tier]
          pill(ws2.cell(row=r_i, column=PRIO_COL), bg, fg)
          ws2.cell(row=r_i, column=PRIO_COL).border = BORDER

          dl = parse_date(job.get("deadline_date"))
          if dl is not None and 0 <= (dl - scan).days <= DEADLINE_SOON_DAYS:
              pill(ws2.cell(row=r_i, column=DEADLINE_COL), *DEADLINE_SOON)
              ws2.cell(row=r_i, column=DEADLINE_COL).border = BORDER

          if job.get("jd_url"):
              link_cell = ws2.cell(row=r_i, column=LINK_COL)
              link_cell.hyperlink = job["jd_url"]
              link_cell.font = Font(name=FONT_NAME, size=10, bold=True, color=LINK, underline="single")

          ws2.row_dimensions[r_i].height = max(26, row_height_for(
              [(row_values[c - 1], widths[c - 1]) for c in WRAP_COLS]))

      autosize(ws2, widths)
      ws2.freeze_panes = "D3"          # cuộn ngang vẫn thấy Nguồn/Domain/Vị trí, cuộn dọc vẫn thấy header
      if jobs:
          data_bar(ws2, f"M3:M{ws2.max_row}", BAR)
      add_table(ws2, table_name, 2, len(headers))
      ws2.sheet_view.showGridLines = False
      ws2.sheet_view.zoomScale = 90

    render_jobs(ws2, table_jobs,
                f"{len(table_jobs)} tin CÒN HẠN (JD ghi rõ hạn nộp và hạn chưa qua)   ·   "
                f"đã loại {n_excluded_exp} tin hết hạn, {n_excluded_loc} tin ngoài phạm vi địa lý   ·   "
                f"{len(unknown_jobs)} tin không ghi hạn nằm ở sheet \"Chưa rõ hạn\"   ·   "
                "sắp sẵn: ưu tiên → độ tin cậy → hạn nộp gần",
                "TinConHan")

    # ==== Sheet 2b: Chưa rõ hạn (MỚI 15/12/2026) ==============================================
    # JD không ghi hạn nộp. KHÔNG phải tin hết hạn — chỉ là không có bằng chứng còn hạn, nên để
    # riêng thay vì trộn vào bảng chính. Phần lớn tin Indeed và trang careers công ty rơi vào đây.
    ws2b = wb.create_sheet("Chưa rõ hạn")
    render_jobs(ws2b, unknown_jobs,
                f"{len(unknown_jobs)} tin KHÔNG GHI HẠN nộp hồ sơ   ·   không có nghĩa là đã đóng: "
                "hãy gọi/email nhà tuyển dụng hoặc kiểm trang careers trước khi apply   ·   "
                "cùng cách chấm điểm với sheet \"Tin còn hạn\"",
                "ChuaRoHan")

    # ==== Sheet 3: Khoảng trống kỹ năng ========================================================
    # Gộp 3 mức theo docs/skill-taxonomy.yml — cùng kỹ năng khác cách viết, cùng nhóm, cùng tên
    # khác domain. Dòng nhóm + kỹ năng con thụt vào, bấm −/+ để thu gọn. Đếm trên tin trong bảng.
    ws3 = wb.create_sheet("Khoảng trống kỹ năng")
    h3 = ["Nhóm / Kỹ năng", "Cách viết khác trong JD (đã gộp)", "Domain", "Số tin yêu cầu",
          "Số tin bạn đã khớp", "Ưu tiên bổ sung hồ sơ"]
    banner(ws3, 1, 1, len(h3), "Đã gộp: cùng kỹ năng khác cách viết · cùng nhóm · cùng tên khác domain   ·   "
                               "thanh xám-xanh càng dài = càng nhiều tin cần mà hồ sơ chưa có bằng chứng",
           size=10, height=26)
    for i, h in enumerate(h3, start=1):
        ws3.cell(row=2, column=i, value=h)
    style_header_row(ws3, 2, len(h3))
    ws3.row_dimensions[2].height = 30

    def gap_row(values, is_group, zebra):
        row_i = ws3.max_row + 1
        ws3.append(values + [None])
        ws3.cell(row=row_i, column=6, value=f"=IF(D{row_i}=0,\"-\",(D{row_i}-E{row_i})/D{row_i})")
        ws3.cell(row=row_i, column=6).number_format = "0%"
        for cell in ws3[row_i]:
            cell.border = BORDER
            cell.font = Font(name=FONT_NAME, size=10 if not is_group else 11, bold=is_group,
                             color=INK if is_group else "1E293B")
            cell.alignment = Alignment(vertical="center", wrap_text=cell.column in (2, 3),
                                       horizontal="left" if cell.column <= 3 else "center",
                                       indent=0 if (is_group or cell.column != 1) else 2)
            cell.fill = fill(SOFT) if is_group else (fill(ZEBRA) if zebra else fill(WHITE))
        if is_group:
            ws3.cell(row=row_i, column=1).value = f"▸ {values[0]}"
        else:
            ws3.row_dimensions[row_i].outline_level = 1
        ws3.row_dimensions[row_i].height = max(22, row_height_for([(values[1], 34), (values[2], 20)], base=22))

    for g in gap_groups:
        gap_row([g["group"], f"{len(g['skills'])} kỹ năng", ", ".join(domain_label(d) for d in g["domains"]),
                 g["req"], g["match"]], True, False)
        for k, sk in enumerate(g["skills"]):
            gap_row([sk["skill"], ", ".join(sk["variants"]), ", ".join(domain_label(d) for d in sk["domains"]),
                     sk["req"], sk["match"]], False, k % 2)

    autosize(ws3, [32, 36, 24, 14, 16, 26])
    ws3.freeze_panes = "A3"
    ws3.sheet_properties.outlinePr.summaryBelow = False  # nút thu gọn nằm ở dòng nhóm phía trên
    ws3.sheet_view.showGridLines = False
    if ws3.max_row >= 3:
        data_bar(ws3, f"F3:F{ws3.max_row}", BAR)

    # ==== Sheet 4: Cần bạn xác nhận ============================================================
    ws4 = wb.create_sheet("Cần bạn xác nhận")
    h4 = ["Domain", "Hỏi về", "Tin liên quan", "Câu trả lời của bạn (điền vào đây)"]
    banner(ws4, 1, 1, len(h4), "Điền cột D (ô vàng) rồi copy vào confirmations.yml — xem JF-HD-01 §7", size=10, height=26)
    for i, h in enumerate(h4, start=1):
        ws4.cell(row=2, column=i, value=h)
    style_header_row(ws4, 2, len(h4))
    ws4.row_dimensions[2].height = 30
    for q in data.get("pending_questions", []):
        ws4.append(["", q.get("asked_for", ""), "; ".join(q.get("related_job_titles", [])), ""])
        r_i = ws4.max_row
        for cell in ws4[r_i]:
            cell.font = BODY_FONT
            cell.border = BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        domain_pill(ws4.cell(row=r_i, column=1), q.get("domain", ""))
        ws4.cell(row=r_i, column=4).fill = fill("FEF3C7")
        ws4.row_dimensions[r_i].height = max(26, row_height_for([(ws4.cell(row=r_i, column=3).value, 40),
                                                                 (ws4.cell(row=r_i, column=2).value, 26)]))
    autosize(ws4, [14, 28, 42, 42])
    ws4.freeze_panes = "A3"
    ws4.sheet_view.showGridLines = False

    # ==== Sheet 5: Dữ liệu biểu đồ + vẽ biểu đồ ở Tổng quan ====================================
    ws5 = wb.create_sheet("Dữ liệu biểu đồ")
    ws5.append(["Số liệu nguồn cho 2 biểu đồ ở sheet Tổng quan — script tự ghi, không cần sửa"])
    ws5["A1"].font = NOTE_FONT
    ws5.append(["Mức ưu tiên", "Số tin"])
    tiers = ["Cao", "Trung bình", "Thấp", "Chưa đủ dữ liệu"]
    for t in tiers:
        ws5.append([t, sum(1 for j in table_jobs if priority_tier_for(j) == t)])
    ws5.append([""])
    ws5.append(["Kỹ năng còn thiếu", "Số tin thiếu"])
    skill_start = ws5.max_row          # dòng tiêu đề của bảng kỹ năng
    flat = sorted(((sk["skill"], sk["req"] - sk["match"]) for g in gap_groups for sk in g["skills"]
                   if sk["req"] - sk["match"] > 0), key=lambda x: -x[1])[:8]
    for name, n in reversed(flat):   # đảo để biểu đồ ngang có mục lớn nhất ở trên
        ws5.append([name, n])
    for row in ws5.iter_rows(min_row=2, max_row=ws5.max_row):
        for cell in row:
            cell.font = BODY_FONT
    for rr in (2, skill_start):
        style_header_row(ws5, rr, 2)
    autosize(ws5, [28, 14])

    c1 = BarChart()
    c1.type = "col"
    c1.title = "Số tin theo mức ưu tiên"
    c1.style = 10
    c1.add_data(Reference(ws5, min_col=2, min_row=2, max_row=6), titles_from_data=True)
    c1.set_categories(Reference(ws5, min_col=1, min_row=3, max_row=6))
    c1.legend = None
    c1.y_axis.majorGridlines = None
    c1.y_axis.title = "Số tin"
    s1 = c1.series[0]
    for idx, t in enumerate(tiers):
        pt = DataPoint(idx=idx)
        pt.graphicalProperties.solidFill = PILL[t][3]
        pt.graphicalProperties.line.solidFill = PILL[t][3]
        s1.dPt.append(pt)
    s1.dLbls = clean_labels()
    c1.y_axis.majorUnit = 1
    c1.y_axis.scaling.min = 0
    c1.y_axis.delete = False
    c1.x_axis.delete = False
    c1.gapWidth = 60
    c1.width, c1.height = 11.5, 7.5
    ws.add_chart(c1, f"B{chart_row}")

    if flat:
        c2 = BarChart()
        c2.type = "bar"
        c2.title = "Top kỹ năng còn thiếu (số tin)"
        c2.style = 10
        c2.add_data(Reference(ws5, min_col=2, min_row=skill_start, max_row=skill_start + len(flat)), titles_from_data=True)
        c2.set_categories(Reference(ws5, min_col=1, min_row=skill_start + 1, max_row=skill_start + len(flat)))
        c2.legend = None
        c2.x_axis.majorGridlines = None
        c2.y_axis.majorGridlines = None
        s2 = c2.series[0]
        s2.graphicalProperties.solidFill = CHART_NEUTRAL
        s2.graphicalProperties.line.solidFill = CHART_NEUTRAL
        s2.dLbls = clean_labels()
        c2.y_axis.majorUnit = 1
        c2.y_axis.scaling.min = 0
        c2.y_axis.delete = False
        c2.x_axis.delete = False
        c2.gapWidth = 50
        c2.width, c2.height = 12.5, 7.5
        ws.add_chart(c2, f"H{chart_row}")
    else:
        ws.cell(row=chart_row, column=8, value="Không còn kỹ năng nào thiếu trong các tin ở bảng.").font = NOTE_FONT

    for sheet in wb.worksheets:  # in ra: khổ ngang, vừa 1 trang chiều rộng
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True

    wb.active = 0  # mở file là thấy dashboard Tổng quan
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    print(json.dumps({
        "out": str(out_path),
        "jobs_in_table": len(table_jobs),
        "jobs_excluded_expired": n_excluded_exp,
        "jobs_excluded_unreadable": n_excluded_unread,
        "jobs_unknown_deadline": len(unknown_jobs),
        "jobs_excluded_by_location": n_excluded_loc,
        "skill_gap_groups": len(gap_groups),
        "warnings": warnings,
        "note": "NHỚ chạy recalc.py của skill xlsx trước khi gửi file.",
    }, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    grp = ap.add_mutually_exclusive_group(required=True)
    grp.add_argument("--out-dir", help="Thư mục ghi file; script tự đặt tên <từ-khoá>_<ngày-quét>.xlsx (khuyến nghị)")
    grp.add_argument("--out", help="Đường dẫn file đầy đủ (ghi đè quy tắc đặt tên)")
    args = ap.parse_args()
    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    if args.out_dir:
        out = unique_path(Path(args.out_dir) / output_filename(data))
    else:
        out = Path(args.out)
    build(data, str(out))


if __name__ == "__main__":
    main()
