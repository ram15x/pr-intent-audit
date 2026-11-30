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
