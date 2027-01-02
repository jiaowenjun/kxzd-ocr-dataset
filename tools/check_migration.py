"""Audit the frozen 2.0 → 3.0 cutover against its ledger and optional original files."""
from __future__ import annotations

import argparse
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from annotation_v3 import SPEC, VERSION, check, loads
from audit_v3 import audit, digest, restore
from check_collections import sha256
from gj_updates import source_hash
from migrate_v3 import ROOT, check_report, inputs, page_paths


def compare_page(args):
    root, original, archive, folder, row, record = args
    pid = row["page_id"]
    try:
        file, side = page_paths(folder.name, pid)
        path = folder / "labels/annotations" / file.name
        data = path.read_bytes()
        attachment = (archive / side).read_bytes()
        check(digest(data) == record["page_sha256"], "3.0 digest mismatch")
        check(digest(attachment) == record["attachment_sha256"], "attachment digest mismatch")
        raw = restore(attachment, data)
        check(digest(raw) == record["source_sha256"], "2.0 digest mismatch")
        if original:
            check(raw == (original / path.relative_to(root)).read_bytes(), "different original bytes")
        page = loads(data)
        check(source_hash(page, row) == record["gj_sha256"], "source text digest mismatch")
        check(page["image"]["sha256"] == row["image"]["sha256"] == record["image_sha256"],
              "image digest mismatch")
        counts = audit(loads(raw), page)
        counts.update(bytes_2=len(raw), bytes_3=len(data), bytes_attachment=len(attachment))
        return counts
    except Exception as exc:
        raise ValueError(f"{pid}: {exc}") from exc


def verify(root, original, selected, jobs):
    archive = root / "migrations/2.0-to-3.0"
    check((archive / "attachments").is_dir(),
          "local migration attachments required (excluded from Git). "
          "Use tools/check_collections.py to validate a public checkout.")
    cutover = loads((archive / "cutover.json").read_bytes())
    verification = loads((archive / "verification.json").read_bytes())
    report = loads((archive / "report.json").read_bytes())
    ledger = (archive / "manifest.jsonl").read_bytes()
    check(cutover["verification_sha256"] == sha256(archive / "verification.json")
          and verification["report_sha256"] == sha256(archive / "report.json")
          and verification["manifest_sha256"] == digest(ledger) == report["manifest_sha256"],
          "migration report digest mismatch")
    check(verification["status"] == "passed" and verification["format"] == VERSION,
          "unverified candidate batch")
    rows, stamps, excluded = inputs(root, None)
    check(cutover["data"] == stamps and cutover["schema_sha256"] == sha256(SPEC)
          and cutover["book_version"] == (root / "VERSION").read_text().strip(), "wrong cutover snapshot")
    for folder in {folder for folder, _ in rows}:
        manifest = loads((folder / "manifest.json").read_bytes())
        check(manifest["collection_version"] == cutover["collection_version"], "wrong collection version")
    old_stamps = inputs(original, None)[1] if original else report["inputs"]
    check_report(report, old_stamps, len(rows), b"")
    check(excluded == report["excluded_no_image"] and len(excluded) == verification["excluded_no_image"],
          "coverage changed")
    tasks, expected = [], set()
    for (folder, row), line in zip(rows, ledger.splitlines(), strict=True):
        record = loads(line)
        check((record["page_id"], record["collection"]) == (row["page_id"], folder.name),
              "ledger order or identity mismatch")
        expected.add(archive / page_paths(folder.name, row["page_id"])[1])
        if not selected or row["page"] in selected:
            tasks.append((root, original, archive, folder, row, record))
    check(not selected or len(tasks) == len(selected), "unknown or excluded page")
    check(expected == set((archive / "attachments").rglob("*.gz")), "unexpected attachment set")
    totals = Counter()
    with Pool(jobs) as pool:
        for i, counts in enumerate(pool.imap(compare_page, tasks, chunksize=8), 1):
            totals.update(counts)
            if i % 500 == 0:
                print(f"{i}/{len(tasks)}", flush=True)
    if not selected:
        check(dict(totals) == report["totals"], "audit totals differ")
    print(f"Verified {len(tasks)} pages, restored {totals['bytes_2']} bytes, excluded {len(excluded)} pages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="frozen 3.0 working tree")
    parser.add_argument("--original-root", type=Path, help="also compare directly to the 2.0 data tree")
    parser.add_argument("--pages", type=int, nargs="+")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    verify(args.root.resolve(), args.original_root, set(args.pages or []), args.jobs)
