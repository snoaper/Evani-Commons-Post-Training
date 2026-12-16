"""Verify the archive/clone. Use --full for the full release and --replay to test patches."""
import argparse
from collections import defaultdict
import hashlib
from pathlib import Path
import subprocess
import tempfile

from prepare import ROOT, SPLITS, load, datasets, serialize


def check(ok, label):
    if not ok:
        raise ValueError(f"Check failed: {label}")


def local(root, name):
    f = (root / name).resolve()
    check(f.is_relative_to(root) and not Path(name).is_absolute(), name)
    return f


def replay(edit):
    with tempfile.TemporaryDirectory() as name:
        work = Path(name).resolve()
        for change in edit["files"]:
            src = change["before"]
            if src:
                path = local(work, change["path"])
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(local(ROOT, src).read_bytes())
        subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn",
                        str(local(ROOT, edit["patch"]))], cwd=work, check=True)
        actual = {f.relative_to(work).as_posix() for f in work.rglob("*") if f.is_file()}
        check(actual == {c["path"] for c in edit["files"]}, edit["patch"])
        for change in edit["files"]:
            check(local(work, change["path"]).read_bytes() == local(ROOT, change["after"]).read_bytes(),
                  change["path"])


def verify(full=False, apply=False, decode=False):
    if decode:
        from PIL import Image
    rows = {r["id"]: r for r in load("rounds")}
    edits = load("edits")
    legacy = load("legacy")
    feedback = load("owner_feedback")
    check((len(rows), len(edits), len(legacy), len(feedback)) == (191, 60, 227, 23), "record counts")
    splits = defaultdict(set)
    used = set()
    for r in [*rows.values(), *legacy]:
        check(r["split"] in SPLITS, r["id"])
        splits[r["group"]].add(r["split"])
        paths = [r["reference"], *r.get("renders", [r.get("render")])]
        for p in filter(None, paths):
            splits[p].add(r["split"])
            used.add(p)
        for p in r.get("source", {}).values():
            splits[p].add(r["split"])
        if r.get("review"):
            review = r["review"]
            weights = {"silhouette": 25, "structure": 25, "material": 20, "colour": 15, "lighting": 15}
            values = review["categories"]
            check(all(0 <= values[k] <= 20 for k in weights), r["id"])
            total = sum(w * values[k] / 20 for k, w in weights.items())
            check(abs(total - review["score"]) <= .051, r["id"])
        if r.get("repeat_of"):
            check(rows[r["repeat_of"]]["renders"] == r["renders"], r["id"])
    check({f["id"] for f in feedback} == {k for k, v in rows.items() if v["publication"] == "refused"},
          "owner decisions")
    for e in edits:
        x, y = rows[e["before"]], rows[e["after"]]
        check(all(x[k] == y[k] for k in ("asset", "style", "series", "reference", "split"))
              and x["split"] == e["split"] and x["round"] + 1 == y["round"]
              and x["renders"][0] != y["renders"][0] and x["commit"] != y["commit"], e["patch"])
        delta = round(y["review"]["score"] - x["review"]["score"], 1)
        same = bool(x["review"]["model"]) and x["review"]["model"] == y["review"]["model"]
        winner = y if delta > 0 else x
        rank = same and abs(delta) >= 5 and winner["publication"] != "refused"
        check(e["delta"] == delta and e["same_reviewer_model"] == same
              and e["repair_target"] == (rank and delta > 0)
              and e["score_preference"] == (winner["id"] if rank else None), e["patch"])
        for c in e["files"]:
            check(c["after"] == y["source"][c["path"]], c["path"])
            for p in filter(None, (c["before"], c["after"])):
                splits[p].add(e["split"])
        if apply:
            replay(e)
    check(all(len(s) == 1 for s in splits.values()), "split overlap")
    manifest = {r["path"]: r for r in load("media")}
    check(used == set(manifest) and len(used) == 700, "media index")
    check({p for p in splits if p.startswith("source/")} ==
          {p.relative_to(ROOT).as_posix() for p in (ROOT / "source").iterdir()}, "source inventory")
    for task, sets in datasets().items():
        for split, examples in sets.items():
            f = ROOT / "tasks" / task / (split + ".jsonl")
            check(f.read_bytes() == serialize(examples), f)
            for ex in examples:
                question = ex["prompt"] if "prompt" in ex else ex["messages"][0]["content"]
                check(question.count("<image>") == len(ex["images"]), ex["id"])
                check(all(splits[p] == {split} for p in ex["images"]), ex["id"])
    checksums = {}
    for line in (ROOT / "SHA256SUMS").read_text("utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        checksums[rel] = digest
    count = 0
    for name, digest in checksums.items():
        f = local(ROOT, name)
        if name in manifest and not full and not f.exists():
            continue
        check(f.is_file(), name)
        check(hashlib.sha256(f.read_bytes()).hexdigest() == digest, name)
        if name.startswith(("media/", "source/")):
            check(f.stem == digest, name)
        if name in manifest:
            count += 1
            info = manifest[name]
            check(info["bytes"] == f.stat().st_size, name)
            if decode:
                with Image.open(f) as im:
                    im.load()
                    check(im.size == (info["width"], info["height"]), name)
    check(set(manifest) <= checksums.keys() and count >= 7 and (not full or count == 700), "release media")
    print(f"Verified 191 rounds, 60 edits, 227 legacy rows and {count}/700 images.")
    if apply:
        print("All 60 patches reproduced the exact target files.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full", action="store_true", help="Require all 700 images")
    cli.add_argument("--replay", action="store_true", help="Apply each patch in a fresh directory using Git")
    cli.add_argument("--decode", action="store_true", help="Decode every available image with Pillow")
    args = cli.parse_args()
    verify(args.full, args.replay, args.decode)
