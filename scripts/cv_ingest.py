#!/usr/bin/env python3
"""
cv_ingest.py — jobfit-graph (thêm 28/10/2026)

Phần "code làm" của luồng CV → profile.yml (SKILL.md §0.2). Model chỉ làm đúng một việc là
chép thông tin từ CV vào khuôn profile; mọi bước còn lại — đọc PDF, lưu bản cũ, kiểm trích dẫn —
là code, để không bước nào phụ thuộc vào trí nhớ hay thiện chí của model.

Ba lệnh:

  extract  --cv <file.pdf> --out <cv_text.txt>
      Trích text từ CV (pdftotext -layout, dự phòng pypdf). In JSON: số trang, số ký tự,
      `scanned_suspect` = true nếu gần như không có chữ (CV dạng ảnh → cần OCR, xem SKILL.md).

  archive  --profile <profile.yml> --archive-dir <runs/_archive>
      Nếu profile.yml đang có: CHUYỂN (không xoá) sang <archive-dir>/profile-<YYYY-MM-DD>.yml
      (trùng tên → _2, _3...). In JSON đường dẫn bản lưu, hoặc "archived": null nếu chưa có file.

  check    --profile <profile.yml> --cv-text <cv_text.txt>
      Kiểm mọi `evidence` bắt đầu bằng "CV:" trong profile: đoạn trích sau "CV:" phải xuất hiện
      NGUYÊN VĂN trong CV (so khớp bỏ qua hoa/thường, dấu cách, xuống dòng). Trích dẫn không tìm
      thấy = model tự viết thêm → in ra để sửa trước khi đưa người dùng duyệt. Thoát mã 1 nếu có lỗi.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path


def norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").lower()
    text = re.sub(r"[‐-―]", "-", text)          # các loại gạch ngang → "-"
    text = re.sub(r"[“”\"'‘’`]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def cmd_extract(args):
    cv = Path(args.cv)
    text, method = "", None
    try:
        r = subprocess.run(["pdftotext", "-layout", str(cv), "-"], capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            text, method = r.stdout, "pdftotext"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    if not text.strip():
        try:
            from pypdf import PdfReader
            text = "\n".join((p.extract_text() or "") for p in PdfReader(str(cv)).pages)
            method = "pypdf"
        except Exception as e:  # noqa: BLE001 — lỗi nào cũng phải hiện ra
            print(json.dumps({"ok": False, "error": f"Không đọc được PDF: {e}"}, ensure_ascii=False))
            sys.exit(1)
    try:
        from pypdf import PdfReader
        pages = len(PdfReader(str(cv)).pages)
    except Exception:  # noqa: BLE001
        pages = None
    Path(args.out).write_text(text, encoding="utf-8")
    chars = len(re.sub(r"\s", "", text))
    print(json.dumps({
        "ok": True, "out": args.out, "method": method, "pages": pages, "chars": chars,
        "scanned_suspect": chars < 200,
    }, ensure_ascii=False))


def cmd_archive(args):
    prof = Path(args.profile)
    if not prof.exists():
        print(json.dumps({"archived": None, "note": "Chưa có profile.yml — không có gì để lưu trữ"}, ensure_ascii=False))
        return
    dest_dir = Path(args.archive_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"profile-{date.today().isoformat()}.yml"
    i = 2
    while dest.exists():
        dest = dest_dir / f"profile-{date.today().isoformat()}_{i}.yml"
        i += 1
    shutil.move(str(prof), str(dest))
    print(json.dumps({"archived": str(dest)}, ensure_ascii=False))


def iter_evidence(node, path="profile"):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "evidence" and isinstance(v, str):
                yield path, v
            else:
                yield from iter_evidence(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from iter_evidence(v, f"{path}[{i}]")


def cmd_check(args):
    import yaml
    try:
        profile = yaml.safe_load(Path(args.profile).read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"profile.yml không phải YAML hợp lệ: {e}"}, ensure_ascii=False))
        sys.exit(1)
    cv_norm = norm(Path(args.cv_text).read_text(encoding="utf-8"))
    checked, bad = 0, []
    for path, ev in iter_evidence(profile):
        if not ev.strip().upper().startswith("CV:"):
            continue
        quote = ev.strip()[3:].strip()
        checked += 1
        # Cho phép nhiều đoạn trích nối bằng " … " hoặc " | " — từng đoạn phải có thật trong CV
        parts = [p for p in re.split(r"\s*(?:…|\.\.\.|\|)\s*", quote) if p.strip()]
        missing = [p for p in parts if norm(p) not in cv_norm]
        if not parts or missing:
            bad.append({"field": path, "not_found_in_cv": missing or [quote]})
    status = profile.get("review_status")
    print(json.dumps({
        "ok": not bad, "evidence_checked": checked, "evidence_not_in_cv": bad,
        "review_status": status,
    }, ensure_ascii=False, indent=1))
    sys.exit(0 if not bad else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract"); e.add_argument("--cv", required=True); e.add_argument("--out", required=True)
    a = sub.add_parser("archive"); a.add_argument("--profile", required=True); a.add_argument("--archive-dir", required=True)
    c = sub.add_parser("check"); c.add_argument("--profile", required=True); c.add_argument("--cv-text", required=True)
    args = ap.parse_args()
    {"extract": cmd_extract, "archive": cmd_archive, "check": cmd_check}[args.cmd](args)


if __name__ == "__main__":
    main()
