#!/usr/bin/env python3
"""
reducer.py — jobfit-graph

Việc code làm thay model (xem graph-spec.md §5, §8, §13): dedupe theo content_hash,
gộp job-store giữa các đợt, và ĐẾM 6 anchor + 3 metric tiến độ loop. Model (Claude) không
được tự đếm hay tự ước lượng các con số này — chỉ đọc kết quả script in ra.

Hai subcommand, chạy tuần tự trong một đợt (loop):

  phase1  — sau khi source_worker + extractor + data_quality_verifier xong một đợt.
            Dedupe theo content_hash, carry-forward job cũ, tính Jobs_Found / Jobs_Readable /
            JD_Completeness + 3 metric tiến độ loop (jobs_new, jobs_carried, read_coverage_delta).

  phase2  — sau khi fit_comparator (3 trục) + fit_verifier xong. Tính Evidence_Readiness /
            Fit_Coverage và ghi anchors.json cuối cùng của đợt đó.

Dùng lại giữa 3 đợt trong CÙNG một lần chạy: gọi phase1 rồi phase2 ba lần liên tiếp, mỗi lần
trỏ --prev-store / --prev-anchors vào output của đợt trước.
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

KEY_FIELDS = ["title", "company", "skills_required", "years_exp", "location", "work_mode"]


def normalize_text(text: str) -> str:
    """Chuẩn hoá ĐƯỢC làm: gộp khoảng trắng, NFC unicode.
    TUYỆT ĐỐI KHÔNG: đổi hoa/thường, bỏ số liệu/đơn vị, sửa tên công ty/hệ thống.
    (xem graph-spec.md — nguyên tắc mượn từ SA-KT-01 §13, tránh cache lệch vì trích khác)."""
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def content_hash(job: dict) -> str:
    """Băm trên JD text đã trích & chuẩn hoá — không băm bytes trang HTML thô, và không
    băm các field có thể đổi vô hại giữa hai lần xem cùng một tin (view count, ngày cào)."""
    basis = normalize_text(
        "|".join(
            str(job.get(k, "")) for k in
            ["title", "company", "location", "jd_text", "salary", "work_mode"]
        )
    )
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:16]


def field_completeness(job: dict) -> float:
    present = 0
    for f in KEY_FIELDS:
        v = job.get(f)
        if v not in (None, "", [], "null"):
            if f == "skills_required" and isinstance(v, list) and len(v) == 0:
                continue
            present += 1
    return present / len(KEY_FIELDS)


def cmd_phase1(args):
    new_jobs = json.loads(Path(args.new_jobs).read_text(encoding="utf-8"))
    if not isinstance(new_jobs, list):
        sys.exit("new_jobs.json phải là một list JobRequirement")

    store = {}
    if args.prev_store and Path(args.prev_store).exists():
        prev = json.loads(Path(args.prev_store).read_text(encoding="utf-8"))
        store = prev.get("jobs", {})

    prev_hashes = set(store.keys())
    new_hashes_seen_this_loop = set()

    for job in new_jobs:
        h = job.get("content_hash") or content_hash(job)
        job["content_hash"] = h
        new_hashes_seen_this_loop.add(h)
        if h in store:
            # đã có: cập nhật last_seen, KHÔNG ghi đè field cũ bằng field rỗng của lần đọc mới
            existing = store[h]
            for k, v in job.items():
                if v not in (None, "", []):
                    existing[k] = v
            existing["last_seen_run"] = args.run_id
        else:
            job["first_seen_run"] = args.run_id
            job["last_seen_run"] = args.run_id
            store[h] = job

    jobs_new = len(new_hashes_seen_this_loop - prev_hashes)
    jobs_carried = len(prev_hashes - new_hashes_seen_this_loop)  # có sẵn, không đọc lại đợt này
    denom = jobs_new + jobs_carried
    read_coverage_delta = round(jobs_new / denom, 4) if denom > 0 else None

    readable = [j for j in store.values() if j.get("fetch_status") == "ok"]
    jobs_found = len(store)
    jobs_readable = len(readable)
    jd_completeness_pct = (
        round(sum(field_completeness(j) for j in readable) / jobs_readable * 100, 1)
        if jobs_readable else 0.0
    )
    # MỚI 04/09/2026: đếm bằng code, không phải model tự đếm — location_in_scope được
    # data_quality_verifier gán trước khi tới reducer (xem graph-spec.md §2b).
    jobs_excluded_by_location = sum(1 for j in store.values() if j.get("location_in_scope") is False)

    out_store = {"run_id": args.run_id, "jobs": store}
    Path(args.out_store).write_text(json.dumps(out_store, ensure_ascii=False, indent=2), encoding="utf-8")

    anchors_partial = {
        "run_id": args.run_id,
        "jobs_found": jobs_found,
        "jobs_readable": jobs_readable,
        "jd_completeness_pct": jd_completeness_pct,
        "jobs_excluded_by_location": jobs_excluded_by_location,
        "loop_metrics": {
            "jobs_new": jobs_new,
            "jobs_carried": jobs_carried,
            "read_coverage_delta": read_coverage_delta,
        },
    }
    Path(args.out_anchors).write_text(json.dumps(anchors_partial, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(anchors_partial, ensure_ascii=False, indent=2))


def cmd_phase2(args):
    store = json.loads(Path(args.store).read_text(encoding="utf-8"))["jobs"]
    anchors_partial = json.loads(Path(args.anchors_partial).read_text(encoding="utf-8"))

    readable = [j for j in store.values() if j.get("fetch_status") == "ok"]
    jobs_readable = len(readable)

    fully_assessed = 0
    evidenced = 0
    for j in readable:
        fit = j.get("fit")
        if not fit:
            continue
        axes = ["skills_axis", "experience_axis", "context_axis"]
        if all(a in fit for a in axes):
            fully_assessed += 1
            # evidence_readiness: mọi claim matched=true phải có evidence_refs không rỗng (frozen rule #1/#7)
            ok = True
            for a in axes:
                for item in fit[a].get("matched", []):
                    if not item.get("evidence_refs"):
                        ok = False
            if ok:
                evidenced += 1

    evidence_readiness_pct = round(evidenced / jobs_readable * 100, 1) if jobs_readable else 0.0
    fit_coverage = f"{fully_assessed}/{jobs_readable}"

    anchors = dict(anchors_partial)
    anchors["evidence_readiness_pct"] = evidence_readiness_pct
    anchors["fit_coverage"] = fit_coverage

    Path(args.out_anchors).write_text(json.dumps(anchors, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(anchors, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("phase1", help="dedupe + Jobs_Found/Jobs_Readable/JD_Completeness + metric tiến độ loop")
    p1.add_argument("--new-jobs", required=True)
    p1.add_argument("--prev-store")
    p1.add_argument("--run-id", required=True)
    p1.add_argument("--out-store", required=True)
    p1.add_argument("--out-anchors", required=True)
    p1.set_defaults(func=cmd_phase1)

    p2 = sub.add_parser("phase2", help="Evidence_Readiness + Fit_Coverage sau khi 3 trục chấm xong")
    p2.add_argument("--store", required=True)
    p2.add_argument("--anchors-partial", required=True)
    p2.add_argument("--out-anchors", required=True)
    p2.set_defaults(func=cmd_phase2)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
