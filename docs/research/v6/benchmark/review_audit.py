"""Recheck geometry and composition concerns raised in the KXZD v5 review.

All numerical outputs are derived from the v0.0.2 annotations and saved CNN
outputs.  Oracle-frame results are explicitly diagnostic and never presented
as model performance.  The audit cannot replace independent human review.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

V5_BENCHMARK = Path(__file__).resolve().parents[2] / "v5" / "benchmark"
sys.path.insert(0, str(V5_BENCHMARK))

from common import GRID, R as V5R, label, load, reference, rows, groups  # noqa: E402
from evaluate import decode, spans  # noqa: E402
from distance import edits  # noqa: E402
from prepare import iou  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def save_json(name: str, data: dict) -> None:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def save_csv(name: str, records: list[dict]) -> None:
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def f1(tp: int, ref: int, pred: int) -> dict:
    return {
        "tp": tp,
        "ref": ref,
        "pred": pred,
        "precision": tp / pred if pred else 0.0,
        "recall": tp / ref if ref else 0.0,
        "f1": 2 * tp / (ref + pred) if ref + pred else 0.0,
    }


def grid_key(obj) -> tuple:
    return tuple(float(v) for v in obj[0])


def greedy_spatial(gt: list, pred: list, threshold: float = .50) -> list[tuple[int, int, float]]:
    if not gt or not pred:
        return []
    gboxes = np.asarray([o[3] for o in gt], dtype=float)
    pboxes = np.asarray([o[3] for o in pred], dtype=float)
    # Equivalent to all-pairs IoU but skip pairs with disjoint projections.
    pairs = []
    for gi, g in enumerate(gboxes):
        overlaps = ((pboxes[:, 0] < g[2]) & (pboxes[:, 2] > g[0]) &
                    (pboxes[:, 1] < g[3]) & (pboxes[:, 3] > g[1]))
        for pi in np.flatnonzero(overlaps).tolist():
            score = iou(g, pboxes[pi])
            if score >= threshold:
                pairs.append((score, gi, pi))
    used_g, used_p, matched = set(), set(), []
    for score, gi, pi in sorted(pairs, reverse=True):
        if gi not in used_g and pi not in used_p:
            used_g.add(gi)
            used_p.add(pi)
            matched.append((gi, pi, score))
    return matched


def project_grid_to_box(key: tuple, box: list[float]) -> list[float]:
    x, y, r, s = key
    left, top, right, bottom = box
    return [left + x * (right-left) / 16, top + y * (bottom-top) / 24,
            left + r * (right-left) / 16, top + s * (bottom-top) / 24]


def project_grid_to_quad(key: tuple, quad: list) -> list[float]:
    x, y, r, s = key
    q = np.asarray(quad, dtype=float)

    def point(u, v):
        return ((1-u)*(1-v)*q[0] + u*(1-v)*q[1] + u*v*q[2] + (1-u)*v*q[3])

    pts = np.asarray([point(x/16, y/24), point(r/16, y/24),
                      point(r/16, s/24), point(x/16, s/24)])
    return [float(pts[:, 0].min()), float(pts[:, 1].min()),
            float(pts[:, 0].max()), float(pts[:, 1].max())]


def geometry_status_audit(panel: list[dict]) -> dict:
    frame = Counter()
    cell = Counter()
    ink = Counter()
    human_frame_pages = set()
    test_pages = set()
    for r in panel:
        d = label(r)
        test_pages.add(r["page"])
        frame[d["frame_annotation"].get("status", "missing")] += 1
        if d["annotation_status"]["frame_edges"] == "human_verified":
            human_frame_pages.add(r["page"])
        for c in d["cells"]:
            if not c["empty"]:
                cell[c.get("geometry_status", "missing")] += 1
        for g in d["glyphs"]:
            ink["ink_box_present" if g.get("ink_bbox_xyxy") is not None else "ink_box_empty"] += 1
    verified = {r["page"] for r in rows("split.csv") if r["human"] == "1"}
    assert len(verified) == 411 and verified & test_pages == human_frame_pages
    return {
        "test_pages": len(test_pages),
        "test_pages_overlapping_411_human_verified_frame_pages": len(human_frame_pages & test_pages),
        "frame_status": dict(frame),
        "occupied_cell_geometry_status": dict(cell),
        "glyph_ink_bbox_status": dict(ink),
        "interpretation": "The current pixel-box reference is exported cell/grid geometry. It is not a set of independently annotated ink contours.",
    }


def annotation_for_grid(d: dict) -> dict:
    by_key = {}
    for obj in reference(d):
        if obj[2] > 1:
            by_key[grid_key(obj)] = obj
    return by_key


def fixed_grid_baseline(train_rows: list[dict], test_rows: list[dict]) -> dict:
    occupied_by_page = {}
    train_counts = Counter()
    for r in train_rows + test_rows:
        d = label(r)
        occupied = set(annotation_for_grid(d))
        occupied_by_page[r["page"]] = occupied
        if r["split"] == "train":
            train_counts.update(occupied)
    n_train = len(train_rows)
    # A fixed grid predicts a location when more than half of the training
    # pages occupy it. It uses no test image, label, frame or page metadata.
    prediction = {tuple(float(v) for v in grid) for grid, count in train_counts.items() if count > n_train / 2}

    def score(subset: list[dict]) -> dict:
        ref_n = pred_n = tp = 0
        per_collection = defaultdict(lambda: [0, 0, 0])
        for r in subset:
            gt = occupied_by_page[r["page"]]
            hit = len(gt & prediction)
            ref_n += len(gt)
            pred_n += len(prediction)
            tp += hit
            a = per_collection[r["collection"]]
            a[0] += hit
            a[1] += len(gt)
            a[2] += len(prediction)
        return {
            "pages": len(subset),
            "fixed_predicted_slots_per_page": len(prediction),
            "pooled": f1(tp, ref_n, pred_n),
            "by_collection": {k: {"pages": sum(1 for r in subset if r["collection"] == k),
                                  **f1(*v)} for k, v in per_collection.items()},
        }
    assert prediction <= set(GRID)
    return {
        "train_pages": n_train,
        "decision_rule": "predict each logical candidate occupied if present in strictly more than half of the 400 training-panel pages",
        "test": score(test_rows),
        "training_occupancy_prevalence": len(train_counts),
        "candidate_inventory": len(GRID),
    }


def run_seed(seed: int, panel: list[dict], frames: dict, vocab: dict) -> tuple[dict, list[dict]]:
    inv_vocab = {v: k for k, v in vocab.items()}
    output = np.load(V5R / f"out{seed}.npz")
    records = []
    grand = Counter()
    by_collection = defaultdict(Counter)
    previous = {r["page"]: r for r in rows(f"pages{seed}.csv")}
    quad_projection = Counter()
    bbox_projection = Counter()
    free_cross_addr = 0
    free_matches = 0
    slot_pairs = 0
    slot_iou_hits = 0
    joint_pixel_tp = 0
    joint_text_tp = 0
    for r, p, c in zip(panel, output["p"].reshape(160, 760, 6), output["c"].reshape(160, 760), strict=True):
        d = label(r)
        gt_objects = [o for o in reference(d) if o[2] > 1]
        gt_map = {grid_key(o): o for o in gt_objects}
        frame_row = frames[r["page"]]
        pred = decode(p, c, list(map(float, frame_row["box"].split())), inv_vocab)
        pred_groups = spans(pred)
        pred = [o for o in pred if o[2] > 1]
        pr_map = {grid_key(o): o for o in pred}
        assert len(gt_map) == len(gt_objects) and len(pr_map) == len(pred)
        common = set(gt_map) & set(pr_map)
        g = grand
        gc = by_collection[r["collection"]]
        g["pages"] += 1
        g["slot_tp"] += len(common)
        g["slot_ref"] += len(gt_map)
        g["slot_pred"] += len(pr_map)
        gc["slot_tp"] += len(common)
        gc["slot_ref"] += len(gt_map)
        gc["slot_pred"] += len(pr_map)
        for key in common:
            score = iou(gt_map[key][3], pr_map[key][3])
            slot_pairs += 1
            if score >= .5:
                slot_iou_hits += 1
            ref_text = gt_map[key][1]
            pred_text = pr_map[key][1]
            is_exact = ref_text == pred_text
            joint_text_tp += int(is_exact)
            joint_pixel_tp += int(score >= .5 and is_exact)
        # Strict pixel matching is address aware. Each prediction can only
        # match the reference occurrence with the identical logical grid key.
        g["address_pixel_tp"] += sum(iou(gt_map[k][3], pr_map[k][3]) >= .5 for k in common)
        g["address_pixel_ref"] += len(gt_map)
        g["address_pixel_pred"] += len(pr_map)
        gc["address_pixel_tp"] += sum(iou(gt_map[k][3], pr_map[k][3]) >= .5 for k in common)
        gc["address_pixel_ref"] += len(gt_map)
        gc["address_pixel_pred"] += len(pr_map)
        # Free spatial matching exposes cases where IoU matching lands at a
        # different logical address.
        spatial = greedy_spatial(gt_objects, pred)
        free_matches += len(spatial)
        free_cross_addr += sum(grid_key(gt_objects[gi]) != grid_key(pred[pi]) for gi, pi, _ in spatial)
        # Re-projection sensitivity uses the reference
        # frame, and separately the stored quadrilateral. It is not a model run.
        ref_frame = d["frame_annotation"]
        rect = [float(v) for v in ref_frame["bbox_xyxy"]]
        quad = ref_frame["provenance"]["source_quad"]
        bbox_projection["ref"] += len(gt_map)
        bbox_projection["pred"] += len(pr_map)
        quad_projection["ref"] += len(gt_map)
        quad_projection["pred"] += len(pr_map)
        for key, obj in pr_map.items():
            rect_box = project_grid_to_box(key, rect)
            quad_box = project_grid_to_quad(key, quad)
            ref_obj = gt_map.get(key)
            if ref_obj:
                bbox_projection["tp"] += int(iou(ref_obj[3], rect_box) >= .5)
                quad_projection["tp"] += int(iou(ref_obj[3], quad_box) >= .5)
        key_for = {k: grid_key(obj) for k, obj in zip(d["reading_order"], gt_objects, strict=True)}
        order = {k:i for i,k in enumerate(d["reading_order"])}
        ref_groups = {tuple(key_for[k] for k in sorted(seq, key=order.get)) for seq in groups(d)}
        # A cross-column link joins adjacent members in different large columns.
        def links(seqs):
            return {(x,y) for seq in seqs for x,y in zip(seq,seq[1:])
                    if int((16-x[2])//2) != int((16-y[2])//2)}
        def ends(seqs):
            return {(s[i],i) for s in seqs for i in (0,-1)}
        ref_links, pred_links = links(ref_groups), links(pred_groups)
        ref_ends, pred_ends = ends(ref_groups), ends(pred_groups)
        text = "".join(o[1] for o in gt_objects)
        distance = edits(text, "".join(o[1] for o in pred))
        old = previous[r["page"]]
        assert len(spatial) == int(old["det_tp"]) and distance == int(old["edits"])
        assert len(ref_groups & pred_groups) == int(old["group_tp"])
        assert len(ref_ends & pred_ends) == int(old["bound_tp"])
        page = dict(page=r["page"], collection=r["collection"], occupied_ref=len(gt_map),
                    occupied_pred=len(pr_map), slot_tp=len(common),
                    address_pixel_tp_iou50=sum(iou(gt_map[k][3], pr_map[k][3]) >= .5 for k in common),
                    cross_address_spatial_matches=sum(grid_key(gt_objects[i]) != grid_key(pred[j]) for i,j,_ in spatial),
                    spatial_matches=len(spatial), missing_slots=len(gt_map)-len(common),
                    extra_slots=len(pr_map)-len(common), missing_groups=len(ref_groups-pred_groups),
                    extra_groups=len(pred_groups-ref_groups), missing_ends=len(ref_ends-pred_ends),
                    extra_ends=len(pred_ends-ref_ends), missing_links=len(ref_links-pred_links),
                    extra_links=len(pred_links-ref_links), true_links=len(ref_links & pred_links),
                    n_ref_links=len(ref_links), n_pred_links=len(pred_links),
                    scalar_density=1e6*len(text)/((rect[2]-rect[0])*(rect[3]-rect[1])),
                    edits=distance, scalars=len(text), cer=distance/len(text))
        records.append(page)
    result = {
        "seed": seed,
        "pages": len(panel),
        "logical_slot": f1(grand["slot_tp"], grand["slot_ref"], grand["slot_pred"]),
        "address_constrained_cell_box_iou50": f1(grand["address_pixel_tp"], grand["address_pixel_ref"], grand["address_pixel_pred"]),
        "free_spatial_iou50": f1(free_matches, grand["slot_ref"], grand["slot_pred"]),
        "free_spatial_matches_with_different_logical_address": free_cross_addr,
        "free_spatial_match_count": free_matches,
        "cross_address_fraction_of_free_matches": free_cross_addr / free_matches if free_matches else 0,
        "logical_slot_matched_pixel_iou50_rate": slot_iou_hits / slot_pairs if slot_pairs else 0,
        "logical_slot_matched_pairs": slot_pairs,
        "joint_text_and_address_pixel_iou50": f1(joint_pixel_tp, grand["slot_ref"], grand["slot_pred"]),
        "joint_text_and_logical_slot": f1(joint_text_tp, grand["slot_ref"], grand["slot_pred"]),
        "reference_frame_bbox_projection_diagnostic": f1(bbox_projection["tp"], bbox_projection["ref"], bbox_projection["pred"]),
        "reference_frame_quadrilateral_projection_diagnostic": f1(quad_projection["tp"], quad_projection["ref"], quad_projection["pred"]),
        "interpretation": "All pixel references are exported grid-cell boxes. The reference-frame projections use test reference geometry and are diagnostics only, not predictive scores or ink-boundary results.",
        "by_collection": {coll: {
            "logical_slot": f1(v["slot_tp"], v["slot_ref"], v["slot_pred"]),
            "address_constrained_cell_box_iou50": f1(v["address_pixel_tp"], v["address_pixel_ref"], v["address_pixel_pred"]),
        } for coll, v in by_collection.items()},
    }
    result["page_diagnostics"] = {}
    for name in ["pooled", *by_collection]:
        rr = [x for x in records if name == "pooled" or x["collection"] == name]
        def total(k):
            return sum(x[k] for x in rr)
        result["page_diagnostics"][name] = {
            "pages":len(rr), "body_cer":total("edits")/total("scalars"),
            "density_cer_spearman":float(spearmanr([x["scalar_density"] for x in rr],
                                                    [x["cer"] for x in rr]).statistic),
            "slot_set_exact_pages":sum(x["missing_slots"] + x["extra_slots"] == 0 for x in rr),
            "cross_column_links":f1(total("true_links"),total("n_ref_links"),total("n_pred_links")),
            "page_errors":{k:dict(total=total(k), affected=sum(x[k]>0 for x in rr),
                                  median_p90_max=np.quantile([x[k] for x in rr],[.5,.9,1]).tolist())
                           for k in rr[0] if k.startswith(("missing_", "extra_"))}}
    return result, records


def frame_error_quantiles() -> dict:
    fr = rows("frames.csv")
    result = {}
    for name, subset in (("411 human-derived edge pages", [r for r in fr if r["human"] == "1"]),
                         ("160 held-out panel pages", [r for r in fr if r["split"] == "test"])):
        iou_vals = np.asarray([float(r["iou"]) for r in subset])
        mae_vals = np.asarray([float(r["mae"]) for r in subset])
        result[name] = {"pages": len(subset),
                        "mean_frame_iou": float(iou_vals.mean()),
                        "mean_edge_mae_px": float(mae_vals.mean()),
                        "frame_iou_quantiles": {str(q): float(np.quantile(iou_vals, q)) for q in [0, .5, .9, .95, 1]},
                        "edge_mae_px_quantiles": {str(q): float(np.quantile(mae_vals, q)) for q in [0, .5, .9, .95, 1]}}
    return result


def main() -> None:
    import hashlib
    assert hashlib.sha256((V5R / "split.csv").read_bytes()).hexdigest() == (
        "93d7f0f62f111ba4f273afe074e9a802b372f114b3bcac60d3d39f49fba09fd3")
    split = rows("split.csv")
    panel = [r for r in split if r["split"] == "test" and r["panel"] == "1"]
    train = [r for r in split if r["split"] == "train" and r["panel"] == "1"]
    frames = {r["page"]: r for r in rows("frames.csv")}
    vocab = load(V5R / "vocab.json")
    report = {
        "geometry_status": geometry_status_audit(panel),
        "fixed_grid_baseline": fixed_grid_baseline(train, panel),
        "frame_error_quantiles": frame_error_quantiles(),
        "runs": {},
        "size_and_vocabulary": {},
        "method_notes": {
            "pixel_box_reference": "the per-cell bbox_xyxy exported by the annotation pipeline",
            "free_spatial_matching": "one-to-one greedy IoU matching without requiring equal logical grid address",
            "address_constrained_matching": "IoU >= 0.50 only between prediction and reference with the same exact grid_bbox",
            "size_vocab_accuracy": "exact occurrence string match conditional on logical slot being matched; denominators are reported, so this is not an end-to-end rate",
            "oov_definition": "reference occurrence string is absent from the frozen top-1,024 training vocabulary",
        },
    }
    page_records = []
    for seed in (17, 29):
        result, records = run_seed(seed, panel, frames, vocab)
        report["runs"][str(seed)] = result
        page_records.extend([dict(seed=seed, **r) for r in records])
    # Include missed slots in the denominator of each vocabulary stratum.
    report["size_and_vocabulary"] = cell_strata(panel, frames, vocab)
    save_json("review-audit.json", report)
    save_csv("review-audit-pages.csv", page_records)
    print(json.dumps(report, ensure_ascii=False, indent=2))


def cell_strata(panel: list[dict], frames: dict, vocab: dict) -> dict:
    inv = {v: k for k, v in vocab.items()}
    result = {}
    for seed in (17, 29):
        out = np.load(V5R / f"out{seed}.npz")
        acc = defaultdict(Counter)
        for r, p, c in zip(panel, out["p"].reshape(160, 760, 6), out["c"].reshape(160, 760), strict=True):
            d = label(r)
            refmap = {grid_key(o): o for o in reference(d) if o[2] > 1}
            pred = decode(p, c, list(map(float, frames[r["page"]]["box"].split())), inv)
            predmap = {grid_key(o): o for o in pred if o[2] > 1}
            for key, obj in refmap.items():
                size = "large" if key[2]-key[0] == 2 else "small"
                ref_voc = obj[1] in vocab
                status = "in_vocab" if ref_voc else "out_of_vocab"
                st = acc[(size, status)]
                st["reference_occurrences"] += 1
                st["reference_scalars"] += len(obj[1])
                if key not in predmap:
                    st["logical_slot_missed"] += 1
                    continue
                st["logical_slot_matched"] += 1
                pred_text = predmap[key][1]
                st["exact_text_at_matched_slot"] += int(obj[1] == pred_text)
                st["unknown_placeholder_at_matched_slot"] += int(pred_text == "□")
        result[str(seed)] = {}
        for (size, status), c in sorted(acc.items()):
            result[str(seed)][f"{size}_{status}"] = {
                **dict(c),
                "slot_recall": c["logical_slot_matched"] / c["reference_occurrences"] if c["reference_occurrences"] else 0,
                "exact_text_accuracy_given_matched_slot": c["exact_text_at_matched_slot"] / c["logical_slot_matched"] if c["logical_slot_matched"] else 0,
                "joint_occurrence_recall": c["exact_text_at_matched_slot"] / c["reference_occurrences"] if c["reference_occurrences"] else 0,
            }
    return result


if __name__ == "__main__":
    main()
