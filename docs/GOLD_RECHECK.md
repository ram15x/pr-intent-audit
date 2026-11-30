# Second look at the medium/low-confidence labels of the 14-PR gold set (2026-11-30)

Who: Claude, re-reading the full hunk text (not the one-line excerpts in the review sheet). **This is the same annotator that drafted
the labels, so it can catch mistakes but it is not independent review and does not make the set "human reviewed".** No label was
changed: the labels were fixed before the results were seen, and re-labelling after seeing which ones the pipeline misses would let
the benchmark drift toward the pipeline (DECISIONS ad). This file is a sensitivity note only.

19 entries (every non-high-confidence, non-excluded requirement). Result: 16 hold up as labelled; 3 depend on the rule used for "done".

| Entry | Label | Second look |
|---|---|---|
| Canasta-CLI#924 R1-R4 | done | holds: reconcile.yml regenerates config and converges via `up -d`; the test asserts no `stop` |
| Canasta-CLI#924 R5 ("does NOT re-render from the gitops source") | done | **rule-dependent**: a negative requirement; the diff only shows the absence of a re-render step. Strict rule: unclear |
| chunking-strategies-lab#97 R5 (BOM-less unaffected) | done | holds: `utf-8-sig` is a no-op for BOM-less UTF-8 (stated in the added comment) |
| eks-gitops#84 R5 | partial | holds: priorityClassName added; no anti-affinity in the hunk |
| veri#2693 R3, R5 | done | holds: `start = i + 1` per heading, `_tick_wrapped`, and a test hunk for the two-heading case and the already-ticked case |
| sigma#380 R3 ("changes no prompt") | done | **rule-dependent**: negative requirement, evidence is only that no `skills/` hunk exists. Strict rule: unclear |
| sigma#380 R4, R5 | done | holds: JSON records `measured_at` and `commit`; the test and README describe the planted-paragraph control |
| nutriplan#759 R2, R3 | unclear | holds |
| gateway7#150 R2 | partial | holds: workflow added with pinned actionlint; the "invalid workflow fails" half is behaviour, not in the diff |
| gateway7#150 R3 | partial | holds: named steps and SHA pins visible only in the new workflow, not in all workflows |
| gateway7#150 R4 ("existing tests remain enabled") | done | **rule-dependent**: the hunk shows two comment lines; "remain enabled" is an absence. Strict rule: partial or unclear |
| gateway7#150 R5 | done | holds (the "no VM deployment job" half is an absence, but the main half is explicit) |
| assistant_core_lab#26 R5 ("run pytest ...") | unclear | holds: an instruction to run tests, not code |

What it means for the numbers: for the lexical default, 2 of the 9 abstentions on gold-`done` requirements (Canasta R5, sigma R3) are
exactly the negative requirements above, where abstaining is arguably the right answer, so part of the pipeline's "abstained 9" is
label generosity, not a miss. The third (gateway7 R4) the pipeline called `done`. Nothing here supports raising the headline numbers.

Not rechecked yet: the 22 entries of the extra set and the 27 large-set disagreements (8 gold-done judged missing, 19 judged partial).

## Large set: the 27 gold-`done` requirements the lexical pipeline judged `missing` (8) or `partial` (19)
Same caveat: Claude reading the full hunks, same annotator as the drafts, no label changed. Qualitative reading, not a re-score.

**Judged `missing` (8):**
- 5 are real pipeline misses on clear implementations (the gold hunk was not among the 5 shown to the judge): opnDossier#71 R3, kadai#1329 R6 ("Added tests"), gauss-quad#141 R7 ("Add the trapezoidal rule", an entire `src/trapezoid/mod.rs`), StudyConnect#109 R3 (`[StringLength(...)]` added), canvas-lms-kit#20 R6 ("Unit Tests", 567 test lines). Short or generic requirement text gives lexical retrieval little to match.
- 2 are label errors: kadai#1329 R1 and R3 are the bare type names `TaskHistoryEvent` and `ClassificationHistoryEvent`, i.e. splitter fragments that are not requirements; they should be `exclude`, not `done`.
- 1 is a generous label: StudyConnect#109 R1 (consistent UTC datetimes) shows `ToUniversalTime()` only in the group and comment mappers: `partial` at best.

**Judged `partial` (19)** (rough split of my reading):
- about 6 labels are generous because the diff cannot show the whole requirement: Youtarr#306 R3 and R5 (the labels' own notes say "'all' cannot be verified"), StudyConnect#109 R2 (vague) and R4 (diff exposes a `User` object, not a user id), upm#32 R1 (the `npm install` step is not a code change), Youtarr#304 R3 ("improve mocking patterns").
- about 6 involve very large hunks (Noesis#285 R2 and R5: one 484-line hunk; bec_widgets#686 R4: 240 lines; gauss-quad R4; project-relay R3; reduct-grafana#28 R2). The judge sees about 2,800 characters per hunk (`hunk_view`: the lines most related to the requirement plus neighbours), so on a 484-line hunk it sees a fraction. Untested hypothesis: a larger per-hunk budget for top-ranked hunks would turn some of these into `done`.
- about 7 are arguable (partial is a defensible reading): kadai#1329 R4 (three entities), juntagrico R3 (spread over files), gauss-quad R5, and others.

What it means: the large-set recall of 0.48 mixes three things: retrieval misses (about 5 of 27), label generosity or errors (about 9 of 27), and a possible view-size effect (about 6 of 27). Only the first and third are pipeline problems. Not rechecked: the 22 extra-set entries.

## Decisions on the rule-dependent labels (assistant's call, delegated by the owner, 2026-11-30)
- Rule used for any future relabel: **strict**, i.e. `done` means the added lines show it; an absence of a change ("does NOT ...", "changes no prompt", "remain enabled") is `unclear`.
- No label was changed (DECISIONS ad: relabelling after seeing results biases the benchmark). The three affected entries (Canasta#924 R5, sigma#380 R3, gateway7#150 R4) stay `done` in the JSON and are listed here as rule-dependent.
- Two clear label errors are also left in place but named: kadai#1329 R1 and R3 are splitter fragments (type names), not requirements, and should be `exclude`.
- Sensitivity (computed, not applied): excluding those two entries moves large-set recall on decided `done` from 0.481 (25/52) to 0.500 (25/50). Nothing else is claimed from the rechecks.
