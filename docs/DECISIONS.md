# Decisions log

## 2026-11-24 — Angle
Ticket-vs-PR checking already ships in Qodo, CodeRabbit, cubic and Augment, and all need a linked Jira/Linear ticket.
We build around the gap: **the ask is the prompt you gave a coding agent** (or an issue/PR body), not a ticket.
Three pillars: (1) agent-PR auditor, (2) public fault-injection benchmark as proof, (3) deterministic evidence verification as the engine.

## Stack changes vs the handoff SOP
- No Ollama (too slow on this machine). Cloud free tiers only: Gemini + Groq, OpenRouter as fallback. Every call cached by prompt hash.
- Groq free tier is ~8K tokens/min on gpt-oss-120b, so prompts stay small: one requirement + its hunks per call.
- Free-tier prompts may be used for training (Gemini): public repos only.
- Free limits are unstable; recheck on the provider console before each benchmark run.

## Repo
Name: pr-intent-audit (public). Not pushed yet.

## 2026-11-24 — Multi-model judges that learn
- 2+ judges from different model families (Gemini, Groq gpt-oss, Qwen) judge each requirement independently.
- A learned combiner (logistic regression / small GBM) trained on benchmark ground truth replaces plain voting. Features: each judge's verdict, evidence-verified flag, hunk-match score, diff size.
- Memory of past mistakes: retrieve similar failed cases into the prompt (in-context learning, no fine-tuning).
- Stretch: fine-tune a small open model on stored traces (Colab free GPU).
- Honesty: evaluate with repo-held-out cross-validation and confidence intervals; compare against single judge and plain voting; report if the combiner does not win.
- Every run is traced from day one so training data accumulates.

## 2026-11-24 — Our own models, no API keys (supersedes the API-key plan above)
Owner decision: the judging models are built by us, not rented. Rationale: ownership, zero quota risk, reproducible, stronger portfolio story.
- Training data comes free from the benchmark engine: take merged PRs, inject faults (revert hunks, add unrelated hunks), labels are known by construction. No LLM labeler.
- Model 1 `relevance`: cross-encoder (requirement sentence, hunk) -> relevant? Replaces keyword/embedding retrieval.
- Model 2 `verdict`: classifier (requirement, relevant hunks) -> done/partial/missing. Extractive: it points at hunks/lines, it never generates quotes, so fabricated evidence is impossible by construction.
- Model 3 `creep`: classifier for orphan hunks -> supporting / unrequested.
- Ensemble: 2+ different architectures/seeds, learned combiner (see above) trained on held-out repos.
- Requirements: rule-based splitting of checklists/sentences first; no LLM needed for v1.
- Frontier LLMs appear only as optional baselines in the benchmark, off by default.
- Training on free GPU (Kaggle/Colab) with small pretrained code encoders; inference on CPU.
- Risk: small models may reason worse than frontier LLMs. We measure and report.

## 2026-11-24 — First real report exposed a limit (keep in README "Where it fails")
- Audit of py-tg-moder#93 marked 3/3 requirements DONE from the same two generic hunks (config + test file); rank 100. Evidence lines were the first lines of the hunk, unrelated to the requirements.
- Root cause 1: the relevance model was trained on PR-level labels (hunk from same PR = relevant), so it cannot separate requirements WITHIN one PR. Our 0.908 requirement-level F1 only measures the cross-PR case.
- Root cause 2: evidence selection took first lines, not matching lines.
- Root cause 3: Russian ask vs English code model (no multilingual support).
- Mitigation now: a requirement is DONE only if a line in the cited hunk shares vocabulary with it; otherwise UNCLEAR.
- Real fix needs within-PR training signal: hand-labelled requirement->hunk gold set, and/or a multilingual encoder.

## 2026-11-24 — Gold eval: relevance model is a PR-membership detector (FAILURE, keep in README)
- Exact fault injection on 7 gold PRs: 0/9 omitted requirements caught. Deleting the hunks that implement a requirement leaves scores ~0.99 because every remaining hunk of the same PR still looks relevant.
- Clean run: a MISSING and a PARTIAL requirement were both called DONE. "done recall 1.0" is meaningless: it says done to everything.
- The earlier 0.908 requirement-level F1 only measured cross-PR discrimination. It does not support any claim about within-PR auditing.
- Fix in progress: within-PR supervision from commits. (commit message -> hunks of that commit) positive; hunks of OTHER commits in the same PR negative.

## 2026-11-24 — Within-PR supervision did NOT work; moving to a hybrid (NEGATIVE RESULT, keep in README)
- Relevance model v2 (CodeBERT + commit-message supervision, gold PRs held out): overall test AUC 0.801 [0.768, 0.845], but WITHIN-PR test AUC 0.502 (n=136 rows): chance.
- A plain IDF keyword overlap gets 0.61 on the same within-PR test rows: the learned model is worse than lexical matching for "which hunk implements this change".
- Gold fault injection (requirement's exclusive hunks deleted): still 0/9 caught. Clean gold run: 1 false MISSING, 2 abstentions, PARTIAL called DONE.
- Why (hypotheses, untested): ~110 PRs with commit supervision is too little; commit messages are often generic ("address review", "docs"); a 125M encoder with 384 tokens saturates on same-PR vocabulary.
- Decision: hybrid. Our components keep what they do well (ingest, requirement cleaning, retrieval, evidence verification, scope-creep orphans, PR-vs-ask mismatch, benchmark). The per-requirement implementation judgement goes to an LLM judge (free-tier APIs) whose output is checked by our verifier and fused by a learned combiner. Measure hybrid vs ours-only on the same gold + fault-injection set.

## 2026-11-25 — Hybrid on 14 gold PRs (46 scored requirements), labels still UNREVIEWED drafts
Judge for almost all new calls: Groq gpt-oss-120b (Gemini free quota exhausted); cached earlier answers mix Gemini 3.5 Flash and Groq.
- Hybrid (our top-5 retrieval -> LLM judge -> our verifier): done-precision 0.966, done-recall 0.824, abstained 5/46, false "done" on not-done 1/7, omitted requirement no longer "done" 10/13 (6/13 as "missing").
- Ablation, judge sees ALL hunks instead of our top-5: recall 0.839, abstained 9/46, faults 9/12. => our relevance model adds nothing measurable on these small (4-12 hunk) PRs. Untested on large PRs.
- Ablation, no verifier: abstained 0, precision/recall unchanged, but faults caught only 7/14 (vs 10/13): without it, a judge keeps saying "done" after the code is deleted. Verifier earns its keep (intervals overlap; suggestive, not proven).
- FLAW found: the fault harness removed only hunks "exclusive" to a requirement, so some faults were partial removals (e.g. sigma R5 kept its test hunk; gh-factory had duplicate files). Fixed: remove ALL hunks a requirement points at; controls = requirements sharing none of them. Numbers above predate the fix.

## 2026-11-25 (b) — Strict fault harness results, 14-PR gold set (labels NOT human-reviewed)

Gold base rate: 39/46 requirements are "done". Any "done precision" must be read against 0.85.

| Variant | done precision | done recall | abstained | faults no longer "done" (95% Wilson) | faults -> "missing" |
|---|---|---|---|---|---|
| ours-only (relevance + verdict + orphan) | 0.868 | 0.943 | 6 | 3/32 (~0.03-0.24) | 0/32 |
| hybrid top5 + verifier | 0.966 | 0.824 | 5 | 21/28 (0.57-0.87) | 15/28 (0.36-0.70) |
| hybrid top5, no verifier | 0.970 | 0.821 | 0 | 19/31 (0.44-0.76) | 15/31 (0.32-0.65) |

Findings:
- Ours-only precision (0.868) is ~ the base rate: it is effectively an "always done" detector on within-PR questions. Confirms the earlier 0/9 and within-PR AUC 0.502 results.
- Hybrid is clearly better than ours-only (intervals do not overlap). The verifier's gain (61% -> 75%) is NOT statistically established: intervals overlap heavily.
- Fault denominators differ per variant (faults are only injected where baseline said "done"); abstained requirements drop out, which is mildly generous to the verified variant.
- Remaining "misses" are partly harness noise: fault removes only the hunks the gold label points at; duplicate files (gh-factory baseline/ vs .github/) and incomplete gold hunk lists leave the requirement legitimately satisfied. True catch rate is likely underestimated, but we cannot say by how much until labels are reviewed.
- Judging is mostly Groq gpt-oss-120b (Gemini quota exhausted); cached answers mix providers.
- Gold labels were written by Claude and the judge is also an LLM: correlated bias is possible. Human review required.


## 2026-11-25 (c) — Re-run after gold corrections; lexical-retrieval ablation INVALID

Gold set after docs/GOLD_CHANGES.md: 42 scored requirements, 39 "done" (base rate 0.929), 3 "partial", 0 "missing".
- ours-only: done precision 0.917 (BELOW the always-"done" base rate), faults 3/32, "missing" 0/32. Within-PR it adds nothing.
- hybrid top5+verifier: precision 0.966, recall 0.824, faults 21/28, 0 judge errors. all-hunks: 20/26. no-verifier: 19/31.
  Fault numbers did not change with the label fixes (faults do not depend on the corrected labels).
- Clean-set metrics are now nearly uninformative (3 not-done items); fault injection is the real evidence.
- Lexical retrieval run: 33-39 of ~100 judge calls failed with Groq HTTP 429 (free-tier rate/daily limit; Gemini quota
  also exhausted), so abstentions and "false alarms" are mostly API failures. Result discarded; do not quote.
  To redo after the quota resets. Lesson: always check `judge_errors` before reading any LLM table (now printed and flagged).

## 2026-11-25 (d) — Splitter noise rules (offline, no API)

bench/eval_splitter.py compares splitter output with gold: before, 59/80 matched outputs were real requirements
(0.738); after dropping process/template noise (checklist boilerplate, issue refs, form fields, "reviewed by"),
59/73 (0.808), with all 59 gold requirements still produced. IN-SAMPLE: I wrote the rules after reading these PRs, so
this overstates real-world gains. Added `Requirement.optional` for bullets under "possible approaches / fix options":
a missing optional requirement no longer lowers the rank. Bug found while testing: noise filtering made single-item
lists fall back to sentence mode; list structure is now judged before filtering. 31 tests pass.

## 2026-11-26 (e) — Retrieval measured without an LLM; no new model training

- Question: is the CodeBERT retriever worth keeping over word overlap? The LLM-based comparison was invalid (judge errors), so we measured retrieval directly: hit@k of the gold hunks (`bench/eval_retrieval.py`, 73 requirements, no quota).
- Result: CodeBERT alone hit@1 0.56 / hit@3 0.81 / hit@5 0.93, no better than lexical (0.57 / 0.88 / 0.94) or BM25 (0.66 / 0.86 / 0.92). Fusion CodeBERT+lexical is nominally best (hit@5 0.97; large PRs 0.80 vs 0.50-0.70) but the large-PR sample is 10 requirements and the intervals overlap.
- Decision: keep lexical as the default (no model files, same accuracy within noise); keep CodeBERT optional; do NOT train or tune more models: the bottleneck is the amount of large-PR gold, not the architecture. Fusion stays a hypothesis until more large-PR labels exist.
- Scope-creep flags: precision 0.25 at the default threshold against a 0.17 base rate (`bench/eval_creep.py`, 7 positives). Documented as low precision.
- Identifier boost (named identifiers / file paths in the requirement matched verbatim in the hunk; weights fixed in advance, run once): hit@1 0.66 -> 0.73 (BM25) and 0.59 -> 0.67 (lexical), hit@5 unchanged, large PRs unchanged (0.60 / 0.70). About 5 of 73 requirements, intervals overlap. Not adopted as default; to be tested end to end (judge verdicts) when quota allows.
- Retrieval scores are now summed in sorted token order, so lexical/BM25 results are deterministic (earlier 0.57 vs 0.59 hit@1 jitter was float summation order over a set).

## 2026-11-26 (f) — Large-PR gold grew 4 -> 7 PRs; retrieval table re-read

- Mining with wider queries added 10 large PRs; 3 were usable and were labelled (Claude draft, unreviewed): Noesis/285, bec_widgets/686, juntagrico-paas/19 (+10 requirements). The other mined PRs were rejected because their "requirements" were checklists, repro steps or unrelated scaffolding.
- With the large-PR sample doubled (n=10 -> 20), the earlier reading changed: plain BM25 on large PRs is the worst (hit@5 0.45 vs 0.80 for lexical; random 0.19), and BM25+identifiers (0.75) / lexical+identifiers (0.80) are close to lexical. The earlier "BM25+identifiers 0.60 vs BM25 0.50 vs lexical 0.70" ordering was noise, which is why single-digit-n comparisons were labelled hypotheses.
- CodeBERT rows were dropped from `retrieval.json` because the gold set changed and this machine has no torch; the owner needs to re-run `python bench\eval_retrieval.py` for them. Earlier CodeBERT numbers (n=73) are in entry (e).
- Lexical stays the default. No retrieval change is adopted.

## 2026-11-26 (g) — CodeBERT re-measured on the larger gold set: no better than word overlap

- Same 83 requirements (20 on large PRs). CodeBERT alone: hit@1 0.53, hit@3 0.76, hit@5 0.89, large-PR hit@5 0.60. Lexical: 0.52 / 0.85 / 0.94 / 0.80. Fusion CodeBERT+lexical: 0.55 / 0.85 / 0.95 / 0.80, i.e. equal to lexical on large PRs.
- The "CodeBERT+lexical fusion looks best" reading in entry (e) (hit@5 0.97, large 0.80 on n=10) did not hold up on the larger sample. It was noise.
- Conclusion: the trained retriever has no demonstrated advantage over word overlap and is worse on its own. Lexical stays the default; CodeBERT stays an optional, documented negative result. No further model training.

## 2026-11-26 (h) — Verifier audit on cached judgments; splitter noise rules

- Of 34 cached judgments reachable with lexical top-5 prompts (63 more prompts were not cached), the verifier downgraded 5 "done" verdicts to unclear. Inspection: in 4 the quoted lines do not exist anywhere in the PR (invented or truncated by the judge), so the downgrade was correct; in 1 the judge cited a file path that matched several hunks. Fix: a bare file path is now resolved to the hunks of that file that contain a quoted line (no quote, no resolution). Now 4 downgrades; verdicts and prompts are unchanged, so the cache stays valid. Small sample, so no rate is claimed.
- Splitter: added rules for definition-of-done template items, short environment key/values (`**Python version**: 3.6.2`), "please run/update..." instructions, and `### 🪜 How to reproduce` style headings (emoji broke the heading match). Gold requirements still produced 72/72; precision on gold-covered outputs 72/86 (0.84), in-sample.

## 2026-11-26 (i) — Escalating judge (experimental, off by default) and local audits

- Why: on large PRs the judge sees only the top-5 hunks, and retrieval hits the right hunk in the top 5 about 80% of the time there (n=20). When pass 1 does not give a verified "done", `--escalate` shows the top 12 (max 2 calls per requirement). Pass 2 replaces pass 1 only if it is a verified done/partial.
- Risk it must be tested for: more chances to find a "done" could raise false "done" verdicts. The fault-injection protocol (`python bench\eval_gold_llm.py lexical escalate`, and `large lexical escalate`) measures exactly that; it is NOT adopted until judge_errors = 0 and fault catch / false-done do not get worse than the same run without `escalate`.
- `pr-audit local` audits a git range or the working tree against an ask file, for work that never went through a PR.

## 2026-11-26 (j) — Bug found by the new whole-pipeline test: cited hunks were also listed as scope creep

- The golden pipeline test showed a hunk that a verdict cites as verified evidence could still be flagged as "possible scope creep" (creep used only the relevance score threshold) and cost 5 points. Fixed: a hunk cited as evidence by any requirement is never creep. The demo report moved from 55 to 65 for this reason (two cited hunks no longer counted). Offline scope-creep precision numbers (`bench/eval_creep.py`) were computed from scores only and are unaffected.
- Added: thin-ask warning (a one-line or list-less ask is flagged on the report), a one-line "N of M requirements have verified evidence" summary, and a "Copy as PR comment" button in the HTML report.

## 2026-11-26 (k) — Licenses: audit, demo replaced, mining filtered

- Audit: 14/26 gold repos permissive, 12 not (none / NOASSERTION / GPL-3.0). The demo report had been built from a repo with no license (it embeds diff lines), so it was regenerated from an MIT repo; the hand-label comparison notes still appear. New demo: 4/4 requirements DONE, one of them (#4) on weak evidence where the hand label is UNCLEAR, 3 scope-creep candidates (-15).
- `bench/mine_large.py` now skips repos without a permissive license (cached in `bench/data/license_cache.json`) and takes a time budget via MINE_SECONDS.
- Owner decision (2026-11-26): keep the 12 non-permissive repos' short requirement excerpts in `bench/gold/*.json`. Residual risk is low, not zero: the excerpts are short and carry no code.

## 2026-11-26 (l) — Large-PR gold 7 -> 9 PRs (permissive licenses only); retrieval re-read again

- Added reduct-grafana/13 (MIT) and kadai/1329 (Apache-2.0), 9 requirements, Claude draft, unreviewed. Not used: concourse/9218 (env-form fields), jni-rs/596 (generic PR checklist), Wahllokalsystem/1794 (German refactor list; non-English).
- Large-PR sample is now n=28. Lexical large-PR hit@5 moved 0.80 -> 0.71 (random 0.26), BM25 0.45 -> 0.46, lexical+identifiers 0.80 -> 0.71, BM25+identifiers 0.75 -> 0.68. Ordering unchanged: lexical-based variants best, plain BM25 worst. The 0.80 figure in entry (g) was a small-sample high; the better estimate is about 0.7.
- CodeBERT rows are dropped again (gold set changed, no torch here). Re-run `python bench\eval_retrieval.py` once labelling stops, so it is done once.

## (m) Why lexical retrieval misses on large PRs (error analysis, no code change)

`python bench/miss_analysis.py` lists the 8 of 28 large-PR requirements where the best gold hunk is outside the top 5 (n is small; read as a pattern, not a rate). Of the 20 hits, 15 are at rank 1–2.

Causes seen in the misses:
- **Bare identifier requirements** (kadai `TaskHistoryEvent`, `WorkbasketHistoryEvent`, `ClassificationHistoryEvent`): sample/test SQL files named `*-history-event.sql` repeat the words and outrank the query implementation hunks. CamelCase is already split by the tokenizer, so this is not a tokenizer gap.
- **Generic requirements** ("Added tests", "Commit the generated folder"): little vocabulary to match, so ranking is close to arbitrary.
- **Docs/instruction files outranking code** in repos that ship many markdown instruction files (opnDossier, upm-entrepreneurship-platform).

Decision: no retrieval change. A path-type prior (down-weight docs/SQL data) would fit these 8 cases but I have no held-out large PRs to check it against, so it would be tuned on the test set. Revisit when the large gold set is bigger. The escalating judge (top-12) is the existing mitigation and is still unmeasured, pending Groq quota.

## (n) Large-PR gold 11 PRs / 47 requirements; retrieval re-read at n=40 large-PR requirements

Added gauss-quad/141 (Apache-2.0, 7 requirements) and StudyConnect-ZHAW/Backend/109 (MIT, 5 requirements); Claude drafts, unreviewed. Four StudyConnect requirements are plain "done"; R1, R2 and R4 are low confidence (vague wording, or the DTO exposes a User object rather than a bare id).
- Retrieval (n=103 requirements, 40 on large PRs, random 0.23 on large): lexical 0.72, lexical+identifiers 0.72, BM25+identifiers 0.72, fusion 0.70, BM25 full text 0.68, lexical full text 0.65, BM25 0.57.
- What changed: at n=28 plain BM25 was clearly worst (0.46) and lexical-based variants led. At n=40 the best variants tie at 0.72 and BM25 on full text (0.68) is close. The earlier ordering claim "lexical beats BM25" is weaker than I said; differences of 0.04 on n=40 are about one or two requirements.
- Decision unchanged: lexical stays the default (simplest, no dependency, tied for best), but no variant is shown to be better. CodeBERT rows are still missing (no torch here).

## (o) PR-template checklists are noise; 13 of 14 newly mined PRs were one repo's template

The last mining run kept 14 PRs; 13 were MaibornWolff/codecharta (BSD-3), whose PR template is a checklist ("changes have been manually tested", "CHANGELOG.md has been updated", ...). Those are process items, not requirements on the code, so labelling them would have added meaningless rows to the gold set. Not used.
- Splitter: added the template phrases to NOISE (test `test_pr_template_checklist_is_noise`). The miner needs 3-8 requirements after splitting, so such PRs are no longer collected. The 13 PRs were removed from the local large pool (they stay in `large_rejected.txt`).
- Used: canvas-lms-kit/20 (MIT), 6 requirements, Claude draft, unreviewed. "Code Style: PSR-12" is labelled unclear (not verifiable from a diff); the class-structure and DocBlock items are medium confidence.
- Splitter re-measure (in-sample, the gold sets also grew): 93 of 107 matched outputs are real requirements (0.87), all 93 gold requirements are still produced. Not comparable with the earlier 72/86.
- Lesson: one repo can dominate a mined batch. Mining should cap PRs per repo (not done yet).

## (p) First end-to-end run of the lexical default (Groq gpt-oss-120b judge, 14-PR gold, judge_errors = 0)

`python bench\eval_gold_llm.py lexical`: 42 requirements scored, 7 abstained (unclear). Done precision 0.963, done recall 0.812 [0.65, 0.91]; false "done" on not-done 1/3; faults on not-done requirements caught 18/26 [0.50, 0.83]; faults that remove everything a requirement points at (missing) caught 10/26 [0.22, 0.57]; false alarms on other requirements 1/22. Gold labels are single-annotator.
- Versus the earlier CodeBERT-retrieval hybrid (precision 0.966, recall 0.824, caught 21/28, missing 15/28): done precision and recall are the same within noise. The fault-catch numbers are lower for lexical (missing 10/26 vs 15/28), but the intervals overlap and the denominators differ, so this is a direction to watch, not a demonstrated loss. Together with the retrieval benchmark (no variant demonstrably better) it supports keeping lexical as the dependency-free default.
- Where the 5 false "missing" on gold-done come from: not retrieval. For nutriplan R1, gateway7 R3, agents-system R4 and Canasta R1 the best gold hunk is ranked 1-2 of the top 5, and the judge still answered missing/partial. Findings:
  - The judge sees only added/removed lines, no unchanged context. For nutriplan R1 the changed lines in the gold hunk are doc comments about cache-first reads; the judge said the code was "syntactically broken", a reason it could not know from fragments. That is a real limitation of the diff-only view, not fixable offline (the bundles hold no unchanged lines).
  - Some of the gold labels are generous (nutriplan R1 rests on a doc-comment hunk plus a test). Review before treating these as judge errors.
  - Not examined further: how many of the 7 unclear are verifier rejections vs judge uncertainty.
- Still to measure: `--escalate`, naive baseline, partial-fault variant, large-PR runs.

## (q) Judge quota is the bottleneck: what the free tiers allow, and what the wrapper now does

- Groq free plan, `openai/gpt-oss-120b` (read Nov 2026 from Groq's published limits as quoted by third-party pages; the console shows the real numbers for the account): 30 requests/min, 1,000 requests/day, 8K tokens/min, 200K tokens/day, per organisation and per model, so extra keys do not help. The 200K/day cap matches the observation that one full evaluation uses a day's quota.
- Alternatives checked: Cerebras' free 1M tokens/day tier ended in July 2026 (current offer needs a payment method and a $5 credit that expires), OpenRouter free models are 50 requests/day. Neither fits a free-only rule. Other Groq models have their own daily caps, but mixing judge models inside one table would make it incomparable, so not done.
- The invalid naive run (`judge_errors` 7, HTTP 429) was a quota problem. Successful calls are cached on disk, so a rerun only pays for the uncached ones.
- Wrapper changes: reports the provider-measured tokens of each run (`groq_tokens` in the printed call counts), and a 429 that names a per-day cap now stops retrying for that provider instead of retrying 6 times with waits of up to a minute per call.
- Run order that spends the least: `eval_naive.py` (rerun, only the failed calls), then `eval_gold_llm.py lexical escalate` (the first pass is cached from the lexical run, so only the wider second pass is new), then `eval_partial.py`, then large-PR runs one per day.

## (r) Why the verifier requires every quote to exist (offline replay of cached judge answers, `bench/verifier_policy.py`)

Of the 7 gold-done requirements that came out "unclear" in the lexical run, 6 were a judge "done" that the verifier downgraded because a quoted line does not occur in a cited hunk (1 was a judge error). Looking at those quotes: most are modified, merged or cut mid-line, not exact; a few are the exact line wrapped in extra quotation marks or with escaped quotes. Loosening the string matching (strip wrapping quotes, unescape, drop a trailing ellipsis) rescues only 1 of the 6 requirements, so the matching is not the main cause.

Policy experiment (14-PR gold, cache-only replay, nothing written to results; the "all" row reproduces the real run exactly):

| rule | abstained | done precision | done recall | caught (not-done faults) | caught (missing faults) | false alarm on other reqs |
|---|---|---|---|---|---|---|
| all quotes must verify (current) | 7 | 0.963 | 0.812 | 18/26 | 10/26 | 1/22 |
| at least one quote must verify | 1 | 0.97 | 0.842 | 18/31 | 12/31 | 0/28 |

Reading it: the looser rule recovers 6 abstentions and lifts recall by 0.03, but more requirements are now judged done, so more faults are run against them and 13 of 31 slip through (catch rate 0.58 vs 0.69). One judge call was not cached in the looser replay (`judge_errors` 1), so treat it as approximate. Decision: keep "all quotes must verify". It costs some recall on requirements the judge got right, and it is the part that makes removed requirements stay caught. Recall is the price of the evidence guarantee, and the report shows such cases as unclear, not as missing.

## (s) Large-PR gold 16 PRs / 74 requirements; retrieval re-read at n=61 large-PR requirements

After the miner fix (it now remembers finished search pages) three runs kept 0, 1 and 6 PRs. Labelled four (Claude drafts, unreviewed, all permissive): reduct-grafana/28 (MIT), Youtarr/306 and 304 (ISC), ita-challenges-frontend/753 (MIT). Not used: kata/17 (design statements), ServiceDesk-Lite/75 (one-word requirements), Wahllokalsystem/2483 (German).
- Labelling notes worth knowing: several requirements are unclear on purpose (reduct R4/R5, Youtarr/304 R4 file move, ita R5 where the issue text and the diff disagree) and one is excluded (ita R4, explicitly deferred). reduct R3 is partial: a format action exists but formatOnType/formatOnPaste are off. "All components"-style requirements are labelled done with medium confidence because "all" cannot be verified from a diff.
- Retrieval (n=124 requirements, 61 on large PRs, random 0.22 on large): lexical 0.77, lexical+identifiers 0.77, BM25 0.64. Stable-to-higher than the n=45 read (0.73); the gap to BM25 is back to about 0.13. Still a candidate ordering, not an established one.

## (t) Correction: the judge can be given unchanged context lines; opt-in `context` flag added (untested)

Entry (p) said the diff-only view could not be fixed offline because bundles hold no unchanged lines. That was wrong: every hunk (4,549 of 4,549 checked) carries `text` with the surrounding context lines; the judge prompt just never used it. Added `context=True` to `hunk_view`/`build_prompt`/`judge_requirement` and an `eval_gold_llm.py ... context` flag. Default stays off, so existing prompts, caches and results are unchanged (the cache replay still reproduces the lexical run). Hypothesis to test when quota allows: for requirements like nutriplan R1 the context shows the surrounding code the doc comment describes, so false "missing" may drop. It also adds tokens per prompt, and the verifier already accepts quotes from the hunk text. Not claimed to help until measured: `python bench\eval_gold_llm.py lexical context`.

## (u) Local web app

`pr-audit serve`: stdlib HTTP server + one HTML file, no new dependencies, so installation stays `pip install -e .`. Reuses the HTML report as the result view (iframe, sandboxed without same-origin, so report content cannot call the API). The pipeline setup moved from the CLI into `pipeline.py` so both entry points run identical code; `run_audit` got an optional progress callback.
- Security: local-only bind; session cookie (HttpOnly, SameSite=Strict) plus Host check against CSRF and DNS rebinding; JSON-only POSTs; run ids validated (no path traversal); one audit at a time.
- Verification done: 56 Python tests, headless-DOM UI smoke test (13 checks). Not done: a visual check in a real browser. File URLs were refused by the browser tool and the sandbox declined starting a local server for it, so the layout has only been reviewed from code. Treat visual polish as unverified until someone opens it.
- Not built: cancelling a running audit, multi-user use, authentication beyond the local cookie.

## (v) `--escalate` and the naive baseline: what the saved runs show, and what they do not (14-PR gold, lexical retrieval)

Written from the saved result files (`gold_eval_llm_lexical_escalate_top5.json`, `gold_eval_llm_naive.json`), not from new runs. The draft for this entry came from an outside review; I re-checked every number against the files.

- `--escalate` (second pass over the top 12 hunks), `judge_errors` 0: done precision 0.967, recall 0.829; abstained 4 (was 7); faults no longer "done" 19/29 (was 18/26); "missing" faults caught 11/29 (was 10/26); false alarms 1/24 (was 1/22); false "done" on not-done 1/3 (unchanged).
  Reading: abstentions fell and nothing else moved beyond noise. The risk named in entry (g), more chances to find a "done" raising false "done", did not show up here, but with only 3 not-done requirements the set cannot show it. Not adopted as default. Large-PR escalate is still unmeasured.
- Naive baseline (one prompt, whole PR): INVALID, `judge_errors` 7 (HTTP 429). Its partial numbers (done precision 1.0, recall 0.722, faults no longer "done" 19/26, "missing" faults caught 16/26, false alarms 4/28) must not be compared with the pipeline: failed calls change the denominators. They do say the pipeline's accuracy edge over a plain prompt is unproven, and may not exist.
- Consequence for the claims: the README must not say retrieval or the verifier improves accuracy. What is shown is the evidence guarantee (every quote is real diff text) and the abstain behaviour.
- Corrected in the same pass: the generated caveat said precision "must be read against 0.85"; the base rate is 39/42 = 0.93. Also stated explicitly now: the gold set has no `missing` labels (done 39, partial 3, unclear 4, excluded 21).
- Next: rerun `eval_naive.py` until `judge_errors` = 0 (successful calls are cached), then record the comparison here even if the naive prompt wins.

## (w) Evidence rule: added lines only (offline replay, no quota)
An outside review noted the verifier accepted quotes from any line of the raw hunk (context and removed lines too), while the
judge is told to quote added lines. Added `verify.ADDED_ONLY` (default still False, so published numbers reproduce) and
`bench/verifier_added_only.py` (cache replay, 14-PR gold set, judge_errors 0):
- legacy: abstained 7, precision 0.963, recall 0.812, caught 18/26, false alarm 1/22
- added-only: abstained 9, precision 0.960, recall 0.800, caught 18/24, false alarm 3/16
Two more requirements fall to `unclear` and the eligible-fault denominators shrink, so the two rows are not directly comparable.
The stricter rule matches the guarantee we state (a quoted line is a line the change added). Default switch + README refresh pending owner call.

## (x) Naive whole-PR baseline, clean run (judge_errors 0)
14-PR gold set, 42 requirements, labels single-annotator. Naive: precision 1.0, recall 0.744 [0.59,0.85], abstained 0,
false-done 0/3, faults no longer done 22/29 [0.58,0.88], faults called missing 20/29 [0.51,0.83], false alarms 2/28.
Lexical pipeline: 0.963 / 0.812, abstained 7, 1/3, 18/26 [0.50,0.83], 10/26 [0.22,0.57], 1/22.
Read: all intervals overlap; the naive prompt is at least as good at flagging omissions and calls them `missing` far more
often (the pipeline answers `unclear` when the verifier cannot confirm), while the pipeline has slightly higher recall on
true `done` and fewer false alarms. No accuracy advantage for retrieval + verifier is demonstrated, and the README now says
so. The pipeline's case rests on checkable evidence, not accuracy. Caveats: 40 of 43 calls came from the cache of the earlier
run (provider mix gemini/groq), the three base-rate-heavy 'done' labels dominate, and no real `missing` labels exist.

## (y) Judge sees unchanged context lines (first clean run, judge_errors 0, 14-PR gold set)
Lexical top-5 + context: precision 0.967, recall 0.879 [0.73,0.95], abstained 6, false-done 1/3, faults no longer done 19/29 [0.47,0.80],
faults called missing 13/29 [0.28,0.62], false alarms 3/23. Default lexical: 0.963 / 0.812, abstained 7, 18/26, 10/26, 1/22.
Read: recall on true `done` rises 0.81 -> 0.88 (and abstentions fall 7 -> 6), but more injected omissions stay `done` (10/29 vs 8/26)
and false alarms rise 1/22 -> 3/23. All intervals overlap, so this is not an established gain; it stays opt-in. Cache replay with the
added-lines-only verifier gives identical numbers, i.e. the strict rule costs nothing in this mode. Used 164K Groq tokens (one run = most of a day).

## (z) Defaults changed: added-lines-only evidence, unmapped changes are not scored
- `verify.ADDED_ONLY` is now True. Lexical/escalate/context rows were recomputed from cached judge answers (0 network calls):
  lexical 0.960 / 0.800, abstained 9, faults 18/24 and 10/24, false alarms 3/16 (was 0.963 / 0.812, 7, 18/26, 10/26, 1/22);
  escalate 0.964 / 0.818, abstained 6, 19/27, 11/27, 3/18; context unchanged. Rows from older runs are marked in the table caveat.
- The scope-creep penalty (-5 per hunk, max -20) is gone: flag precision is 0.25. The hunks are listed as "Unmapped changes".
  Demo report regenerated pinned to assistant_core_lab#26 (score now 100 with one requirement not verifiable from a diff; the demo
  note says so). Without the pin the demo picker chose other PRs once more answers were cached; it now also skips low-confidence audits.
- Requirement cap and untracked-file handling: see tests/test_truncation.py, tests/test_local_untracked.py.

## (aa) Partial-fault run (drop only part of the evidence a requirement points at), judge_errors 0
n=14 cases, lexical retrieval, added-lines-only verifier. After removing one of a requirement's hunks the verdict was: done 11,
partial 1, missing 2, unclear 0. "Caught" (no longer done) 3/14 [0.08, 0.48]. Weak truth: the remaining hunks may still satisfy the
requirement (e.g. a test file removed while the implementation stays), so a surviving `done` is not automatically wrong. Read: the audit
mostly notices whole-requirement omissions, not partial ones; no claim about partial implementations is made. Used 25K Groq tokens.

## (ab) Requirement types, ask-file in the Action, "verified N of M"
- `requirement_kind()`: requirements about running something or a check passing ("run pytest", "CI green", "all tests pass") are
  `unclear` with the note "needs execution or CI evidence" and the judge is not called for them. "Add tests" / "update CI config"
  stay implementation. Not applied in `bench/eval_gold_llm.py` (it calls the judge directly), so published benchmark numbers do not
  move; in the 4 gold sets the rule matches 3 requirements (one hand-labelled UNCLEAR, one composite labelled done, one excluded).
- Action input `ask-file` (path in the checked-out repo) is passed to `pr-audit run --ask-file`; never run on a live PR yet.
- Markdown report (used for the PR comment) now states "Verified verdicts: N of M requirements", plus requirements dropped by the cap.

## (ac) Large PRs, extended gold set, lexical + verifier (first clean run: judge_errors 0; 16 PRs, 66 requirements)
Precision 1.0, recall 0.481 [0.35, 0.61], abstained 7, false-done 0/7, faults no longer done 23/25 [0.75, 0.98], called missing 12/25, false alarms 2/14.
Gold `done` (58) -> pred done 25, partial 19, missing 8, unclear 6; gold `missing` 5/5 -> missing. Labels are Claude-drafted, not owner-reviewed.
Offline retrieval check on the 58 gold-done requirements (cache replay, no quota): judged missing: 7 of 8 have no gold hunk in the top-5
(retrieval miss on a big PR; `--escalate` targets exactly this and is untested here); judged partial: 15 of 19 had the gold hunk in the top-5,
so the judge is stricter than the label or the label is lenient (cannot tell without owner review); judged unclear: 6 of 6 had it (verifier downgrades).
Read: on big PRs the pipeline is very cautious (no false done) but under-claims; recall on true done is about half. 67.7K Groq tokens (rest cached).
This table is not comparable with the older 4-PR large rows. Next: `--escalate` on the large set, and owner review of the 19 done-vs-partial disagreements.

## (ad) "done" rule and final pass
Owner left the strict-vs-loose "done" rule to the assistant. Decision: do NOT relabel the gold sets. The labels were drafted before the
results were seen and relabelling afterwards would let the benchmark drift toward the pipeline. The label rule is stated in the README as
single-annotator and unreviewed; owner review (bench/gold/REVIEW_LOCAL.md) remains the way to change labels. README refreshed (added-lines
evidence, 67 tests, large-PR limits, not-measured list); the HTML report no longer says "minus a small penalty"; screenshots flagged stale.

## (ae) Retrieval table with CodeBERT rows restored (retrieval only, no quota; 124 requirements, large n=61)
CodeBERT cross-encoder: hit@1 0.48, hit@3 0.68, hit@5 0.84 [0.76, 0.89], big-PR hit@5 0.69. Lexical: 0.53 / 0.81 / 0.88 [0.81, 0.93], big 0.77.
Fusion CodeBERT+lexical: hit@5 0.89 [0.82, 0.93], big 0.77, i.e. no gain over lexical alone on big PRs. Intervals overlap; the trained model has no
demonstrated retrieval advantage over IDF word overlap, which is why lexical stays the default and the weights stay optional.

## (af) CodeBERT hybrid recomputed under the added-lines-only rule (0 network calls, judge_errors 0)
Precision 0.966, recall 0.824, abstained 5, faults no longer done 21/28 [0.57, 0.87], called missing 15/28 [0.36, 0.70], false alarms 1/19 --
identical to the earlier published row, so the stricter evidence rule changed nothing for this retriever (it did for lexical: abstained 7 -> 9).
Same-rule comparison with lexical (0.960 / 0.800, abstained 9, 18/24, 10/24, 3/16): CodeBERT's point estimates are modestly better, intervals overlap
broadly (n=42, denominators differ). Retrieval-only (ae) says the opposite direction; together: no demonstrated difference. Lexical stays the default
because it needs no model files. Remaining un-recomputed rows: no-retrieval `all` (free from cache: `python bench\eval_gold_llm.py all`).

## (ag) No-retrieval ("judge sees all hunks") recomputed under the added-lines-only rule (0 network calls, judge_errors 0)
Precision 0.964, recall 0.844, abstained 7 (was 9), faults no longer done 21/27 [0.59, 0.89], called missing 16/27 [0.41, 0.75], false alarms 2/18
(earlier: 0.963 / 0.839, 9, 20/26, 16/26, 2/18). On the 14-PR set (mostly small PRs) showing the judge every hunk is as good as retrieval plus top-5,
which matches the README: retrieval's value is cost and the free-tier token limit on large PRs, not accuracy. Every table row now uses the same verifier rule.

## (ah) Large-set recheck of the 27 disagreements (qualitative; labels unchanged)
See docs/GOLD_RECHECK.md. Of 8 gold-done judged missing: 5 retrieval misses on clear implementations, 2 non-requirement labels (type-name fragments), 1 generous label.
Of 19 judged partial: about 6 generous labels, about 6 on very large hunks (judge sees ~2,800 characters per hunk), about 7 arguable.
Hypothesis to test when quota allows (needs a flag, not built): a larger per-hunk character budget for the top-ranked hunks. Not measured, no claim made.

## (ai) First real-work audit attempt was invalid; it exposed a score-inflation display bug
`pr-audit local docs/real_runs/ask_phase1.txt --base 9b375b4 --head 0a02217` (2026-12-01): 5 of 6 judge calls failed (Groq "daily quota exhausted", Gemini
ReadTimeout), so no verdict was read and the output files were deleted. Quota note: Groq's limit behaves like a rolling 24 h window, not a fixed reset time
(the large run at ~22:40 IST the day before still counted). The failed run also printed `rank: 100 (matches the ask)` with only 1 of 6 requirements decided.
Fixed: when more than 30% of requirements are undecided (or any were not audited) the band reads "low confidence: only N of M requirements verified" and the
HTML pill is neutral instead of green (tests/test_low_confidence_band.py). The frozen labels in docs/real_runs/phase1_labels.json stay untouched; the audit is to be rerun.

## (aj) Valid rerun of the real-work audit vs frozen labels (2026-12-01)
Rerun of `pr-audit local docs/real_runs/ask_phase1.txt --base 9b375b4 --head 0a02217 --retrieval lexical`: rank 67, 27 unmapped hunks, all 6 judged.
The earlier "rank 100" prints (entry ai) were the invalid quota-failed runs, not a second valid result; 67 is the only valid run so far.
Frozen labels vs tool: R1 done/done, R2 done/done (agree); R3 partial/done (judge reasoned the score excludes unclear; the formula was unchanged, only a display line was added);
R4 done/missing and R5 done/missing (retrieval top-5 missed the hunks in audit.py and requirements.py, which sit in the unmapped list);
R6 partial/done. Agreement 2/6. One run, single annotator, no label changed afterwards. Report: docs/real_runs/phase1_report.md.
Reading: the two "missing" calls are the known lexical top-5 limit; a missing verdict on work that exists is the costly error, and the unmapped list is where a reviewer would catch it.

## (ak) --escalate on the large set, measured (2026-12-02)
`python bench\eval_gold_llm.py lexical escalate large`, 16 PRs, 66 requirements, judge_errors 0 (valid; 175 cache hits, 30 network calls all Groq, 12 provider failures absorbed by retry/fallback).
Done recall 0.673 (35/52) vs 0.481 (25/52) for lexical top-5; precision 1.0; abstained 7 (same); false 'done' on gold-missing 0/7; false alarms 1/23 (was 2/14).
Gold-done confusion: done 35, partial 11, missing 6, unclear 6 (was 25 / 19 / 8 / 6). Faults no longer done 25/35 [0.55, 0.84]; faults -> missing 14/35 [0.26, 0.56] vs 12/25: no gain there.
Reading: escalation mostly rescues retrieval misses and some partial calls; it does not make the judge catch removed code better. Labels are Claude-drafted and were not changed after seeing this result.
