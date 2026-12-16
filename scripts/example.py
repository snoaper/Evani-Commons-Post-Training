"""Inspect a complete before/after example, including in the small Git checkout."""
from prepare import ROOT, load

rows = {r["id"]: r for r in load("rounds")}
edit = next(e for e in load("edits") if e["after"] == "trees-hedgerows-photoreal-s1-r02")
before, after = rows[edit["before"]], rows[edit["after"]]
for path in [before["reference"], *before["renders"], *after["renders"], edit["patch"]]:
    if not (ROOT / path).is_file():
        raise FileNotFoundError(path)

print(before["reference_prompt"])
for row in [before, after]:
    print(f"\nRound {row['round']} scored {row['review']['score']}/100")
    print("Main view:", row["renders"][0])
    print("First issue:", row["review"]["issues"][0])
    print("Proposed fix:", row["review"]["suggestions"][0])
print("\nPatch:", edit["patch"])
for item in edit["files"]:
    print(" ", item["path"])
print("\nOwner feedback on a later revision:")
print(next(r["reason"] for r in load("owner_feedback") if r["explicit_comparison"]))
