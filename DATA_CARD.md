# Data card · Evani Commons v1.0.0

## Origin and scope

Chris Pearson collected these examples during the Evani Commons procedural asset improvement loops in November and December 2026. A generator produced code for a reference, Evani rendered the result, and a model reviewed it. Some rounds led to another edit or a publication decision. The reference set includes AI-generated images. The reference description can differ from the actual instruction given to the coding agent. The training prompts in this package are templates built from the records.

The source ledger contained 481 records. Of these, 191 were modern visual rounds, 12 were separate code-only mechanics exercises, and 278 were migrated records. This release covers the visual work. The older supplement drops ten unscored rows and consolidates 41 repeats by asset, style, round number, rating, note and reference. No agent transcripts, credentials, account names, workstation paths, installation IDs or raw application databases are needed.

## Reading the files

All tables are UTF-8 JSON Lines. File paths in the records are relative to the package root except for `path` inside a patch's file list and the keys of `source`, which identify paths in the historical engine tree. An absent value is JSON null. File names in `source/` and `media/` encode the SHA-256 digest of their original bytes.

| File | Meaning |
|---|---|
| `data/rounds.jsonl` | `id` uniquely identifies a round. Use `asset`, `style`, `series`, `round` for ordering. `group` joins equivalent asset names across styles. `split` is fixed. |
| `data/media.jsonl` | Each unique image's path, width, height and byte count. Original PNG or JPEG pixels, without resizing. |
| `data/edits.jsonl` | `before` and `after` are round IDs. `files` links the old and new selected sources. A null old path indicates a new file. `patch` is a unified Git diff. `delta` is the change in reviewer score. |
| `data/owner_feedback.jsonl` | The owner’s refusal reason, with an explicit preferred and rejected ID only where the direct live baseline was verified. |
| `data/legacy.jsonl` | Older ratings in stars out of five, notes, issues, suggestions, references and renders when available. It has no verified source pairing. |
| `SHA256SUMS` | SHA-256 digests for the full release contents except the manifest itself. |

### Visual rounds

Each modern row has a `reference` image and `renders` in original order with the main view first. There are 95 Gothic, 82 photorealistic and 14 voxel rounds. The 191 rows cover 87 normalized asset groups and 122 asset/style combinations. Two placeholder reference descriptions are null. Two rounds lack a review. Four rounds reuse an earlier reference and complete render sequence. One of those is unscored, leaving 186 scored examples after deduplication.

`triangles` and `tier` are reported build statistics. `commit` is a historical Git ID for provenance. It may be unavailable in the public engine repository. `source` maps selected Rust and WGSL paths to exact snapshot files. The collection omits unrelated engine updates, build products, manifests and other project files. Each edit is restricted to selected paths from the later round. The per-edit file list supplies the baseline even when the earlier round's own selection omitted a file.

The package verifies that each edit connects consecutive rounds in one series with an identical reference, different code and main image, and a Git ancestry relationship. Of 63 distinct consecutive candidates, three lacked the ancestry relationship. Of the 60 included, 50 scored higher and 10 lower. Each patch was applied to its baseline and checked against the selected target bytes. Those checks establish file identity. They do not establish that the isolated patch compiles, reproduces the full scene, or caused the score change.

### Labels and task selection

- **Critique.** The `review` object records a reviewer model label if available, `issues`, `suggestions`, five `categories` out of 20 and a `score` out of 100. Weights are 25% silhouette, 25% structure, 20% material, 15% colour and 15% lighting. Totals have one decimal place. The supervised response includes the critique, category values and aggregate score. Some reviews mention earlier attempts, off-camera details or internal production criteria.
- **Repair.** Start with the earlier reference, views, review and baseline file contents. The assistant target is the observed diff. Default targets require the same known reviewer model label, a gain of at least five points and no recorded owner refusal of the later version. This is a conservative selection rule. Setting `--min-gain 0` yields 30 positive revisions including smaller gains. Long examples can exceed 200,000 characters. Filter with the training tokenizer and image processor to avoid cutting off a patch.
- **Model preference.** Compare two main views against the same reference. Require the same known reviewer model label, an absolute gap of at least five points and no owner refusal of the higher scorer. The choice comes from the original multi-view scores. Candidate order is deterministically shuffled. These labels are derived from ratings, so they can be noisy when only the main view is shown.
- **Owner preference.** The single verified pair comes from a refusal naming the live version in a direct comparison. The refused revision was based on that exact live version. Other refusals remain decision records. A generic refusal does not establish a preferred alternative. The `publication` value records a historical state (`live`, `refused`, or null). A live flag is not an explicit comparative rating.

All supervised messages contain one user request and one assistant target. Image markers are ordered left to right. In preference files, `candidates` lists round IDs in A/B order. Use the text in `prompt` with `images`. The alternatives in `chosen` and `rejected` are single letters. Keep identifiers out of the model input.

### Limits and evaluation

The original reviews are synthetic. In 168 of 189 scored rounds, the author and reviewer model labels match. Even where labels differ, both roles may share biases. Seven of the 60 edits changed reviewer model labels or lacked a comparable label. The data contains repeated attempts on a small number of assets, so adjacent comparisons are correlated. Never interpret win counts as an independent estimate of general capability.

Use the supplied splits for all tasks together. The split assignment keeps styles, repeated renders and known aliases of each asset together. It reserves entire revision series for validation and test, then uses a stable asset-name hash for other groups. There are no identical image or included source blobs across splits. Related material types, shared code patterns and visual motifs can still overlap. For stronger evaluation, collect fresh assets and independent human judgments.

The legacy supplement has 227 scored rows. Of those, 86 have decodable renders and 83 also have a matched reference. Seven historic JPEGs failed decoding and were excluded. Missing media remains null. Legacy feedback is separate from the default training files.

## Reproducibility

```sh
python scripts/verify.py --full --replay --decode
python scripts/prepare.py --out rebuilt
```

The first command requires Git and Pillow. It checks hashes, image decoding, score arithmetic, split separation, record relationships, task-file reproduction and patch replay. The second uses the Python standard library. The included historical source files are inert data and the validator never builds or runs them.

[MIT License](LICENSE) · Copyright (c) 2026 Chris Pearson
