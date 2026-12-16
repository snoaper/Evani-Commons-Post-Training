"""Rebuild training files from the public records. Standard library only."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPLITS = ("train", "validation", "test")


def load(name):
    with (ROOT / "data" / f"{name}.jsonl").open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def read_text(path):
    return (ROOT / path).read_bytes().decode("utf-8")


def display(row):
    prompt = row["reference_prompt"]
    title = row["asset"].replace("-", " ") + " (" + row["style"] + ")"
    return title + ("\nReference description: " + prompt if prompt else "")


def context(row):
    labels = ["Reference: <image>", "Main render: <image>"]
    labels.extend(f"Additional view {i}: <image>" for i in range(1, len(row["renders"])))
    return display(row) + "\n" + "\n".join(labels), [row["reference"], *row["renders"]]


def supervised(uid, images, user, answer):
    return {"id": uid, "images": images, "messages": [
        {"role": "user", "content": user}, {"role": "assistant", "content": answer}
    ]}


def critique(row):
    prefix, images = context(row)
    task = (
        "\nCompare this procedural 3D asset with the reference. Return JSON with an "
        "issues list, a suggestions list of concrete repairs, categories (silhouette, "
        "structure, material, colour, lighting, each out of 20) and score out of 100. "
        "Weight the categories 25%, 25%, 20%, 15% and 15%, respectively."
    )
    review = row["review"]
    answer = {k: review[k] for k in ("issues", "suggestions", "categories", "score")}
    return supervised(row["id"], images, prefix + task, encode(answer))


def repair(edit, before):
    prompt, images = context(before)
    review = before["review"]
    prompt += "\nReview: " + encode({k: review[k] for k in ("issues", "suggestions")})
    prompt += (
        "\nRevise the following Rust or WGSL files to improve the visual match. "
        "Return a unified Git patch only. Keep the existing file paths and interfaces."
    )
    for change in edit["files"]:
        current = read_text(change["before"]) if change["before"] else "(new file)"
        prompt += f"\n\n--- {change['path']} ---\n{current}"
    return supervised(edit["after"], images, prompt, read_text(edit["patch"]))


def preference(rows, preferred, other, label):
    # Randomize the display order independently of which round came later.
    pair = sorted([preferred, other])
    uid = "__".join(pair)
    if hashlib.sha256(uid.encode()).digest()[0] % 2:
        pair.reverse()
    first, second = [rows[key] for key in pair]
    assert first["reference"] == second["reference"]
    prompt = (display(first) + "\nReference: <image>\nCandidate A: <image>\nCandidate B: <image>"
              "\nWhich candidate is a closer visual match to the reference? Answer A or B.")
    return {"id": uid, "label_source": label, "candidates": pair,
            "images": [first["reference"], first["renders"][0], second["renders"][0]],
            "prompt": prompt, "chosen": "AB"[pair.index(preferred)],
            "rejected": "AB"[pair.index(other)]}


def datasets(min_gain=5):
    rows = {r["id"]: r for r in load("rounds")}
    out = {t: {s: [] for s in SPLITS} for t in ("critique", "repair", "preference")}
    for row in rows.values():
        if row["review"] and not row["repeat_of"]:
            out["critique"][row["split"]].append(critique(row))
    for edit in load("edits"):
        x, y = rows[edit["before"]], rows[edit["after"]]
        split = x["split"]
        if (edit["delta"] > 0 and edit["delta"] >= min_gain and edit["same_reviewer_model"]
                and y["publication"] != "refused"):
            out["repair"][split].append(repair(edit, x))
        preferred = edit["score_preference"]
        if preferred:
            other = x["id"] if preferred == y["id"] else y["id"]
            out["preference"][split].append(preference(rows, preferred, other, "model_score"))
    for review in load("owner_feedback"):
        comp = review["explicit_comparison"]
        if comp:
            out.setdefault("owner_preference", {}).setdefault(review["split"], []).append(
                preference(rows, comp["preferred"], comp["rejected"], "owner"))
    return out


def serialize(rows):
    return "".join(encode(r) + "\n" for r in rows).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--min-gain", type=float, default=5, help="Repair threshold, 0 to 100")
    args = parser.parse_args()
    if not 0 <= args.min_gain <= 100:
        parser.error("--min-gain must be between 0 and 100")
    args.out.mkdir(exist_ok=False, parents=True)
    for task, splits in datasets(args.min_gain).items():
        (args.out / task).mkdir()
        for split, rows in splits.items():
            (args.out / task / f"{split}.jsonl").write_bytes(serialize(rows))
            print(task, split, len(rows))
