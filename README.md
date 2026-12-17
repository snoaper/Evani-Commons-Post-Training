# Evani Commons · 3D post-training data

[Download the full dataset (ZIP, 1.06 GB)](https://github.com/snoaper/Evani-Commons-Post-Training/releases/download/v1.0.0/evani-commons-v1.0.0.zip) · [SHA-256](https://github.com/snoaper/Evani-Commons-Post-Training/releases/download/v1.0.0/evani-commons-v1.0.0.zip.sha256) · [Data card](DATA_CARD.md) · [MIT](LICENSE)

How does a coding agent fix a procedural 3D asset after seeing it render? This dataset follows real Evani Commons iterations from a visual reference through Rust and WGSL edits, rendered views, model critiques and owner feedback. It includes **186 distinct scored visual examples** and **60 replayable code changes** across photorealistic, Gothic and voxel styles.

| Reference | Round 1 · 52.8 | Round 2 · 60.5 |
|---|---|---|
| ![Reference photograph of a dense hedge](media/52502c49afdc6888f4b33c1303c6c4a18f579bb687163c5941ba4d4eaa2aeb8c.png) | ![Early hedgerow render with exposed stems](media/354e72e3a8b6cf7578c831bc15e0aa585577e50e284b5b8cea86a346ecba1e1f.png) | ![Revised hedgerow with more foliage near the ground](media/19d7c9a2c133c1d9737cb824b7e1f08d790a52bc310e2b18f8eb51ea23518d7b.png) |

In round 1, the reviewer identified exposed stems below the hedge. [The next patch](patches/trees-hedgerows-photoreal-s1-r02.diff) changed the leaf shader, shrub geometry and scene. The next review found the hedge too bulky. Later, the owner preferred [round 5](media/fd8042b918f4f16eb88debefd9d8bc83b311b4149ad51c046b3108b99543700b.png) over [round 6](media/dc32e48f3d4fc794a1c312aad6740f471330187b76d65790c3be58eba2e51091.png) for its shadows, even though the automated score rose from 74.3 to 74.5. The package keeps that decision separate from model scores.

## Start here

Use the **full dataset ZIP** above for training. The Git checkout and GitHub's automatic source archives include the text data, source snapshots, patches and 13 sample images. The release ZIP includes all 700 images. Extract it and run these commands from its root with Python 3.10+ and Git.

```sh
python scripts/verify.py --full --replay
python scripts/example.py
```

For a Git checkout, use `python scripts/verify.py --replay` and the same example. Add `--decode` to verify every available image with Pillow. No model weights, training service, engine checkout or API key are needed to inspect the data.

## Ready-to-use tasks

| JSONL directory | Train | Validation | Test | Target |
|---|---:|---:|---:|---|
| [critique](tasks/critique) | 141 | 19 | 26 | Structured visual diagnosis, suggested repairs and scores |
| [repair](tasks/repair) | 8 | 2 | 3 | Unified source patch from the earlier code, renders and critique |
| [preference](tasks/preference) | 9 | 2 | 3 | A/B preference inferred from model scores |
| [owner_preference](tasks/owner_preference) | 1 | — | — | A/B preference grounded in a specific owner comparison |

These tasks reuse the same rounds. Train on `train.jsonl` only. Keep validation and test assets held out across tasks. The preference sets are small enough to inspect individually.

Each supervised row has `messages` and `images`. Read image paths relative to the extracted root. Replace each `<image>` marker in order with the matching image using your model's processor. Train on the assistant response only. Preference rows hold the prompt and the two possible completions, `chosen` and `rejected`. Never pass identifiers, split metadata or the result of an edit to the model as part of the question.

```python
import json
from pathlib import Path

root = Path(".")
with (root / "tasks/critique/train.jsonl").open(encoding="utf-8") as stream:
    example = json.loads(next(stream))
images = [root / path for path in example["images"]]
print(example["messages"][0]["content"])
print(json.loads(example["messages"][1]["content"])["issues"][0])
```

To rebuild the task files from the records, run `python scripts/prepare.py --out rebuilt`. To include smaller positive score changes in the repair examples, use `--min-gain 0` with a different output directory. Review long patch examples against the context limit of your training model before tokenization.

## What the archive preserves

- [191 visual rounds](data/rounds.jsonl) across 122 asset and style combinations, including two unscored rounds and repeat renders.
- [60 verified edits](data/edits.jsonl) including improvements and regressions. Every patch reproduces its selected target files byte for byte.
- [23 owner refusals](data/owner_feedback.jsonl) and [227 older scored records](data/legacy.jsonl). The older records are supplemental and excluded from the ready-to-use tasks.

The source files are selected snapshots of procedural generators, scene code and shaders. Rendering them requires the corresponding engine and dependencies. This is a dataset for post-training and evaluation. No trained checkpoint is included.

Released under the [MIT License](LICENSE) by Chris Pearson. See the [data card](DATA_CARD.md) for the selection rules, split design, schema and limitations.

## Project governance

[Chris Pearson (@snoaper)](https://github.com/snoaper) is the sole maintainer of this official repository. He sets the project's direction, decides which contributions to merge, appoints maintainers and publishes official releases.

Community contributions are welcome. You can fork this dataset, maintain your own version and share it under the [MIT License](LICENSE). Independent forks are unofficial unless Chris explicitly endorses them.
