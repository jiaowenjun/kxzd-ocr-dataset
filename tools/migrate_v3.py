"""Parallel 3.0 export, read-back audit and byte-exact recovery of a frozen 2.0 input."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path
import subprocess
import sys
import tempfile

from annotation_v3 import VERSION, check, loads, read_flow, schema, validate
from audit_v3 import attach, audit, digest, encode, restore
from check_collections import checked_path, sha256
from convert_v3 import convert
from gj_updates import source_hash

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = Path(__file__).with_name("gj_layout_v3.mjs")


def inputs(root, selected):
    data = root / "data"
    catalog = data / "catalog.json"
    stamps = {"catalog.json": sha256(catalog)}
    rows, excluded, seen = [], [], set()
    for entry in loads(catalog.read_bytes())["collections"]:
        manifest = data / checked_path(entry["manifest"])
        folder = manifest.parent
        coverage = folder / "labels/coverage.json"
        for file in (manifest, coverage):
            stamps[file.relative_to(data).as_posix()] = sha256(file)
        check(folder == data / entry["name"], "collection path mismatch")
        omitted = {r["page"] for r in loads(coverage.read_bytes())["pages"]}
        expected = set()
        for row in loads(manifest.read_bytes())["pages"]:
            n = row["page"]
            check(n not in seen and row["page_id"] == f"kwyd-{n:05d}", "duplicate or malformed page")
            seen.add(n)
            if row["image"] is None:
                check(n in omitted and row["image_status"] == "not_available", "missing coverage")
                excluded.append(n)
                continue
            check(n not in omitted and row["image_status"] == "available", "uncovered scan")
            expected.add(row["page_id"] + ".json")
            if not selected or n in selected:
                rows.append((folder, row))
        files = {p.name for p in (folder / "labels/annotations").glob("*.json")}
        check(files == expected, f"{folder.name}: unexpected 2.0 page set")
    check(rows and (not selected or selected == {r["page"] for _, r in rows}), "unknown or excluded selection")
    return rows, stamps, excluded


def source_pages(guji, numbers):
    # Spool the source verification to the configured external temporary directory.
    with tempfile.TemporaryFile() as spool:
        subprocess.run(["node", str(BRIDGE), str(guji)], input=encode(numbers), stdout=spool, check=True)
        spool.seek(0)
        for n in numbers:
            data = loads(spool.readline())
            check(data["page"] == n, "source projection order")
            yield data
        check(not spool.read(1), "unexpected source projection")


def page_paths(folder, page_id):
    return (Path("pages", folder, page_id + ".json"),
            Path("attachments", folder, page_id + ".migration.json.gz"))


def _one(args):
    folder, row, gj, output, verify, hash_images = args
    pid = row["page_id"]
    try:
        file, side = page_paths(folder.name, pid)
        raw = (folder / "labels/annotations" / file.name).read_bytes()
        doc = loads(raw)
        check(source_hash(doc, row) == gj["sha256"], "stale .gj")
        image = row["image"]
        check(all(image[k] == doc["image"][k] for k in ("path", "width", "height", "sha256")), "scan identity")
        scan = folder / checked_path(image["path"])
        check(scan.is_file() and (not hash_images or sha256(scan) == image["sha256"]), "missing or different image")
        v3 = convert(doc, gj, digest(raw))
        data = encode(v3)
        if not verify:
            archive = attach(raw, doc, data)
            # Audit serialized bytes, including the actual attachment, before accepting the pair.
            counts = audit(doc, loads(data))
            check(restore(archive, data) == raw, "byte round trip failed")
            for path, value in ((file, data), (side, archive)):
                with (output / path).open("xb") as stream:
                    stream.write(value)
        else:
            actual = (output / file).read_bytes()
            archive = (output / side).read_bytes()
            check(data == actual, "3.0 file differs from fresh projection")
            counts = audit(doc, loads(actual))
            check(restore(archive, actual) == raw, "restored 2.0 file differs")
        counts.update(bytes_2=len(raw), bytes_3=len(data), bytes_attachment=len(archive))
        ledger = {"page_id": pid, "collection": folder.name, "source_sha256": digest(raw),
                  "image_sha256": image["sha256"], "gj_sha256": gj["sha256"],
                  "page_sha256": digest(data), "attachment_sha256": digest(archive)}
        return ledger, counts
    except Exception as error:
        return {"page_id": pid, "collection": folder.name, "error": type(error).__name__,
                "reason": str(error)[:450]}, None


def check_report(report, stamps, requested, differences):
    check(report["format"] == VERSION and report["inputs"] == stamps, "input manifests or version changed")
    check(report["status"] == "passed" and report["failed"] == 0 and not differences, "unresolved differences")
    check(report["requested"] == requested == report["totals"]["pages"], "inconsistent page count")


def migrate(args):
    schema()
    root, guji, output = args.root.resolve(), args.guji.resolve(), args.output.resolve()
    check(not output.is_relative_to(root / "data") and not output.is_relative_to(guji / "datasets"),
          "never write candidates into the source data")
    rows, stamps, excluded = inputs(root, set(args.pages or []))
    numbers = [entry["page"] for _, entry in rows]
    verify = args.command == "verify"
    manifest = output / "manifest.jsonl"
    report = output / "report.json"
    if verify:
        old = loads(report.read_bytes())
        check_report(old, stamps, len(rows), (output / "differences.jsonl").read_bytes())
        check(old["manifest_sha256"] == sha256(manifest), "index digest mismatch")
        previous = list(map(loads, manifest.read_bytes().splitlines()))
        check(len(previous) == len(rows), "use the same page selection as export")
        actual = {p.relative_to(output) for sub in ("pages", "attachments") for p in (output / sub).rglob("*")
                  if p.is_file() and not p.name.startswith(".")}
        check(actual == {p for folder, row in rows for p in page_paths(folder.name, row["page_id"])},
              "wrong candidate file set")
    else:
        output.mkdir(parents=True, exist_ok=False)
        for folder in {f.name for f, _ in rows}:
            for name in ("pages", "attachments"):
                (output / name / folder).mkdir(parents=True)
    counts, accepted, errors = Counter(), [], []
    sources = source_pages(guji, numbers)
    tasks = ((f, row, source, output, verify, not args.skip_image_hash)
             for (f, row), source in zip(rows, sources, strict=True))
    with Pool(args.jobs) as workers:
        for i, (item, stats) in enumerate(workers.imap(_one, tasks, chunksize=8)):
            if stats is None:
                errors.append(item)
                if len(errors) <= 5:
                    print(item, file=sys.stderr, flush=True)
            else:
                if verify:
                    check(previous[i] == item, f"{item['page_id']}: checksum mismatch")
                counts.update(stats)
                accepted.append(item)
            if (i + 1) % 500 == 0:
                print(f"{i+1}/{len(rows)}  errors={len(errors)}", flush=True)
    check(all(sha256(root / "data" / k) == v for k, v in stamps.items()), "manifests changed during migration")
    if verify:
        check(not errors and counts == old["totals"] and excluded == old["excluded_no_image"],
              "verification failed or totals changed")
    else:
        manifest.write_bytes(b"".join(map(encode, accepted)))
        (output / "differences.jsonl").write_bytes(b"".join(map(encode, errors)))
        result = {"format": VERSION, "status": "review" if errors else "passed", "inputs": stamps,
                  "manifest_sha256": sha256(manifest), "original_images_hashed": not args.skip_image_hash,
                  "requested": len(rows), "excluded_no_image": excluded, "failed": len(errors), "totals": counts}
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(counts, sort_keys=True))
    check(not errors, f"{len(errors)} page(s) need review, see differences.jsonl")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("export", "verify"):
        cmd = commands.add_parser(name)
        cmd.add_argument("output", type=Path)
        cmd.add_argument("--root", type=Path, default=ROOT)
        cmd.add_argument("--guji", type=Path, required=True, help="path to the guji-ocr repository")
        cmd.add_argument("--pages", type=int, nargs="+")
        cmd.add_argument("--jobs", type=int, default=3)
        cmd.add_argument("--skip-image-hash", action="store_true", help="for separately hashed inputs only")
    cmd = commands.add_parser("restore")
    cmd.add_argument("candidate", type=Path)
    cmd.add_argument("attachment", type=Path)
    cmd.add_argument("destination", type=Path)
    cmd = commands.add_parser("read")
    cmd.add_argument("candidate", type=Path)
    cmd.add_argument("--flow", default="body")
    cmd.add_argument("--placeholders", action="store_true")
    args = cli.parse_args()
    try:
        run(args)
    except (ValueError, KeyError, OSError, EOFError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))


def run(args):
    if args.command == "restore":
        raw = restore(args.attachment.read_bytes(), args.candidate.read_bytes())
        with args.destination.open("xb") as stream:
            stream.write(raw)
    elif args.command == "read":
        page = loads(args.candidate.read_bytes())
        validate(page)
        check(any(flow["id"] == args.flow for flow in page["flows"]), f"unknown flow: {args.flow}")
        text, _ = read_flow(page, args.flow, placeholders=args.placeholders)
        sys.stdout.buffer.write(text.encode())
    else:
        migrate(args)


if __name__ == "__main__":
    main()
