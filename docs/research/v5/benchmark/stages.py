"""Materialize the hierarchical benchmark table used in KXZD v5.

The scan baseline already performs frame calibration before it decodes grid
cells.  This report exposes that ordering instead of collapsing it into one
score.  It is a diagnostic decomposition, not a claim that logical F1 implies
pixel-perfect reconstruction.
"""
import csv
import json
from pathlib import Path

from common import R, dump


def read(name):
    with (R / name).open() as f:
        return list(csv.DictReader(f))


def mean(rows, field):
    return sum(float(r[field]) for r in rows) / len(rows)


def f1(rows, prefix):
    tp = sum(float(r[prefix + "_tp"]) for r in rows)
    ref = sum(float(r[prefix + "_ref"]) for r in rows)
    pred = sum(float(r[prefix + "_pred"]) for r in rows)
    return {"tp": int(tp), "ref": int(ref), "pred": int(pred), "f1": 2 * tp / max(1, ref + pred)}


if __name__ == "__main__":
    result = {
        "protocol": "frame calibration -> logical grid decoding -> text and relation scoring",
        "stages": {
            "image_alignment": {
                "frame_reference": "human-derived frame evidence on 411 pages and exported frame boxes on 160 held-out panel pages",
                "metrics": ["frame IoU", "edge MAE", "pixel box F1 at IoU >= 0.50"],
                "human_evidence_411": {"frame_iou": 0.927, "edge_mae_px": 32.34},
                "heldout_frame_160": {"frame_iou": 0.924, "edge_mae_px": 33.65},
            },
            "editable_composition": {
                "metrics": ["occupied logical slot F1", "order Kendall tau", "circle F1", "frame-boundary F1", "exact group F1"],
            },
            "text_reconstruction": {
                "metrics": ["joint text and slot F1", "body CER"],
            },
        },
        "runs": {},
        "interpretation": "The frame and grid stages are evaluated separately. A high logical-slot score is compatible with a low pixel-box score because the candidate inventory supplies a regular grid prior.",
    }
    for seed in (17, 29):
        rows = read(f"pages{seed}.csv")
        result["runs"][str(seed)] = {
            "pages": len(rows),
            "logical_slot": f1(rows, "slot"),
            "pixel_box": f1(rows, "det"),
            "large": f1(rows, "large"),
            "blank": f1(rows, "blank"),
            "circle": f1(rows, "circle"),
            "frame_boundary": f1(rows, "bound"),
            "exact_group": f1(rows, "group"),
            "joint_text_slot": f1(rows, "joint"),
            "mean_center_error": sum(float(r["center"]) for r in rows) / max(1, sum(float(r["slot_tp"]) for r in rows)),
            "mean_page_kendall_tau": mean([r for r in rows if r["tau"]], "tau"),
            "body_cer": sum(float(r["edits"]) for r in rows) / sum(float(r["length"]) for r in rows),
        }
    dump("stage-decomposition.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
