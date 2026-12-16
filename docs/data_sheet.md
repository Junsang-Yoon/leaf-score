# Data Sheet — Leaf Score (team A-2 G6)

Same content as Section 4 of the final report (16 Dec 2026). Numbers are copied from the report; file paths are in this repository.

## Source
- Our own video only; no public or institutional data.
- Team members' hands over real leaves. Hands only, no faces or voices.
- Raw video stays private and is not in this repository. The repository holds the labels, clip manifests and region maps (`dataset_meta/`).

## Sessions

| Date | Device | Clips | Use |
|---|---|---|---|
| 4 Dec | Pi 5, final station | 208 (200 in the manifest; the 8 empty-frame clips are not listed) | Train p03, validate p04, locked test p01 and p02 plus a lighting set |
| 21–23 Nov | Phone | 180 + 10 rough handling | Sessions s01–s09, 4 people, both hands. Model v1, and fixing the rule (s01–s07 only) |

Three short pilots chose the method but were not used for any metric or the final model: 26 phone clips on 30 Nov, 12 Pi clips on 1 Dec, and pipeline rehearsals on 2 Dec.

## Conditions (4 Dec)
- One room, fixed camera (about 1 px drift between empty frames, against 32 px with the phone), indoor light, one pair of leaves.
- Each person recorded 45 clips: 36 touches (2 leaves × 3 regions × 6), 4 hovers, 4 pass-bys and 1 empty frame.
- p01 and p02 also recorded 14 lighting clips each (7 bright, 7 dark).

## Counts per split (4 Dec)

| Split | Person | Edge | Vein | Blade | None (hover, pass) | Labelled frames (with a nail box) |
|---|---|---|---|---|---|---|
| Train | p03 | 12 | 12 | 12 | 8 | 253 (201) |
| Validation | p04 | 12 | 12 | 12 | 8 | 347 (282) |
| Locked test | p01, p02 | 24 | 24 | 24 | 15 | 754 (612) |
| Lighting test | p01, p02 | 8 | 8 | 8 | — | included above |

- Split by person, never by frame. p01 and p02 appear in no training or selection file, and the training code refuses them.
- One p02 pass-by clip was cut to 1.1 s and excluded before the run (`pipeline1204/exclude_clips.csv`).
- The final model was retrained on p03 and p04 together after all values were chosen on p04.

## Labelling
- Protocol: `docs/labeling_rulebook_draft.md` (v2.1, 4 Dec). Smallest box around the whole nail of the leading finger; drawn even if the finger hovers, as long as the nail is visible; "none" if more than half the nail is hidden.
- Frames are extracted at 4 per second, near-duplicates removed; about 20% are frames without a hand.
- Training labels started from an automatic draft that two people corrected (449 of 660 reviews changed the box). Test labels were drawn from scratch by two people.
- Double labelling: a random 10% of test images (75, seed 0) were labelled by both people. Nail presence agreed in 75 of 75. In the 68 images where both drew a box, the median centre distance was 2.6 px (90th percentile 5.7, maximum 7.6) and the median IoU 0.739, with 64 of 68 (94.1%) at IoU ≥ 0.5. Thresholds set before labelling (median ≤ 6 px, at least 90% with IoU ≥ 0.5) were met. Report: `results/label_agreement/day1204_lock_report.md`.

## Consent and approvals
- Every member whose hands appear agreed in the team channel on 12 Dec to the use of their recordings for training and evaluation.
- Our ACDT professor reviewed our hand recordings in several meetings and advised on the collection method.
- No children and no visitors were recorded.

## Licences
- YOLO11 is AGPL-3.0 or Ultralytics Enterprise; this repository is released under AGPL-3.0 (`LICENSE`).

## Known gaps
- Four adult team members, one pair of leaves, one room, two lighting conditions with few clips each.
- No children and no visually impaired users.
