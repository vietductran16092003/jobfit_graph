#!/usr/bin/env python3
"""fit_score.py — tính match_confidence / gain / effort / opportunity_score bằng CODE.

MỚI 15/12/2026. Trước đây `synthesis` để Claude tự tính các con số này theo mô tả ở
`rubric/fit-rubric.md`, nên hai lượt chạy trên cùng một dữ liệu có thể ra số khác nhau. Script
này là nơi thi hành duy nhất của công thức ở rubric §1 — rubric mô tả, script tính.

Đầu vào: job-store.json đã được `fit_comparator` gắn field `fit` cho từng job (3 trục, mỗi trục
có `matched[]`/`missing[]`; phần tử `matched` bắt buộc có `evidence_refs`; phần tử `route:
"ask_user"` nằm ở `ask_user[]` và KHÔNG tính vào mẫu số).

    python3 scripts/fit_score.py --store runs/state/job-store.json

Ghi đè tại chỗ các field: match_confidence, gain, effort, opportunity_score, skills_matched,
skills_missing, pending_from_fit. In ra JSON tóm tắt để dán làm dòng tiến độ.
"""
import argparse, json, sys

AXES = ("skills_axis", "experience_axis", "context_axis")
GAIN_W = {"cao": 1.0, "vừa": 0.6, "thấp": 0.3}
EFFORT_W = {"thấp": 1.0, "vừa": 1.6, "cao": 2.5}


def _items(axis, key):
    return [x for x in (axis.get(key) or []) if isinstance(x, dict)]


def score_one(fit: dict):
    """Trả về (match_confidence, gain, effort, opportunity_score, n_matched, n_missing)."""
    n_matched = n_evidenced = n_missing = 0
    # gain chỉ tính trên yêu cầu bắt buộc: skills_axis + experience_axis (context là mong muốn
    # cá nhân, không phải điều kiện nhà tuyển dụng đặt ra) — rubric/fit-rubric.md §1.
    req_matched = req_total = 0
    for name in AXES:
        axis = fit.get(name) or {}
        m, x = _items(axis, "matched"), _items(axis, "missing")
        n_matched += len(m)
        n_missing += len(x)
        n_evidenced += sum(1 for i in m if i.get("evidence_refs"))
        if name != "context_axis":
            req_matched += len(m)
            req_total += len(m) + len(x)

    denom = n_matched + n_missing
    if denom == 0:
        return None, None, None, None, 0, 0
    # Chỉ có trục context (địa điểm/lương) mà không chấm được yêu cầu nào của nhà tuyển dụng
    # thì KHÔNG phải "độ tin cậy 100%" — đó là chưa đủ căn cứ. Xảy ra với JD đọc dở
    # (fetch_status = partial): giữ null để Mức ưu tiên hiện "Chưa đủ dữ liệu" (rubric §1).
    if req_total == 0:
        return None, None, None, None, n_matched, n_missing

    # match_confidence = tỷ lệ field có evidence_refs hợp lệ trên tổng field đã chấm được
    # (ask_user không nằm trong mẫu số vì chưa chấm được) — rubric §1.
    conf = round(100 * n_evidenced / denom)

    if req_total == 0:
        gain = "thấp"
    else:
        r = req_matched / req_total
        gain = "cao" if r >= 0.75 else ("vừa" if r >= 0.5 else "thấp")

    effort = "thấp" if n_missing <= 1 else ("vừa" if n_missing <= 3 else "cao")
    opp = round(GAIN_W[gain] * (conf / 100) / EFFORT_W[effort], 3)
    return conf, gain, effort, opp, n_matched, n_missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    store = json.load(open(a.store, encoding="utf-8"))
    jobs = store.get("jobs", {})
    out, no_fit, no_evidence = [], [], []

    for h, j in jobs.items():
        fit = j.get("fit")
        if not fit:
            no_fit.append(j.get("company", h))
            j["match_confidence"] = None
            j["opportunity_score"] = None
            continue

        # fit_verifier (verifiers/README.md): matched thiếu evidence_refs là LỖI THI HÀNH,
        # không phải trạng thái hợp lệ — báo ra thay vì lặng lẽ chấm điểm.
        for name in AXES:
            for i in _items(fit.get(name) or {}, "matched"):
                if not i.get("evidence_refs"):
                    no_evidence.append(f"{j.get('company')} · {name} · {i.get('name')}")

        conf, gain, effort, opp, nm, nx = score_one(fit)
        j["match_confidence"] = conf
        j["gain"] = gain
        j["effort"] = effort
        j["opportunity_score"] = opp
        j["skills_matched"] = [i["name"] for i in _items(fit.get("skills_axis") or {}, "matched")]
        j["skills_missing"] = [i["name"] for i in _items(fit.get("skills_axis") or {}, "missing")]
        # Mọi missing dạng not_evidenced phải được hỏi lại — schema/fit-assessment.md
        j["pending_from_fit"] = sorted({
            i["name"] for name in AXES
            for i in _items(fit.get(name) or {}, "missing")
            if i.get("reason") == "not_evidenced"
        })
        out.append({"company": j.get("company"), "match_confidence": conf,
                    "gain": gain, "effort": effort, "opportunity_score": opp,
                    "matched": nm, "missing": nx})

    if no_evidence:
        print(json.dumps({"error": "fit_verifier: matched thiếu evidence_refs",
                          "items": no_evidence}, ensure_ascii=False, indent=1))
        sys.exit(2)

    if not a.dry_run:
        json.dump(store, open(a.store, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    scored = [r for r in out if r["match_confidence"] is not None]
    print(json.dumps({
        "jobs_scored": len(scored),
        "jobs_without_fit": no_fit,
        "fit_coverage": f"{len(scored)}/{len(jobs)}",
        "scores": sorted(out, key=lambda r: -(r["opportunity_score"] or 0)),
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
