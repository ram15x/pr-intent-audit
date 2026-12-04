# PR Intent Audit

[![tests](https://github.com/ram15x/pr-intent-audit/actions/workflows/tests.yml/badge.svg)](https://github.com/ram15x/pr-intent-audit/actions/workflows/tests.yml)

Did the pull request do what was asked? Especially when a coding agent wrote it.

Give it a PR URL and the ask (the prompt you gave Claude Code or Codex, or the issue/PR body). It splits the ask into
requirements, finds the hunks that address each one, and reports **done / partial / missing / unclear** with evidence
pinned to diff lines, plus hunks that no requirement claims (listed as unmapped changes, not scored). It never approves or blocks a merge.

```
# any public PR; --ask-file is optional (use it when the ask is a prompt, not the PR body)
pr-audit run https://github.com/ztrange/veri/pull/2693 --out report.md
```

## What this is, and what it is not

**The claim that holds:** every piece of evidence in a report is real diff text. A deterministic verifier checks that each
cited hunk exists and each quoted line is one of the lines the change *added* (unchanged context and removed lines cannot count as evidence); otherwise the verdict becomes `unclear`. A looser verifier rule was
tested and rejected because more removed requirements slipped through (docs/DECISIONS.md, entry r).

**Not shown, and the clean baseline run does not show it:** a naive whole-PR prompt (`bench/eval_naive.py`, one prompt, no retrieval,
no verifier, 0 judge errors) scored precision 1.0, recall 0.744, caught 22/29 injected omissions as no-longer-done and called
20/29 of them `missing`, against 18/24 and 10/24 for the lexical pipeline. Intervals overlap everywhere (n=42 requirements), so
neither is better on this evidence. What the pipeline adds is checkable evidence (every quote is real diff text) and abstention
instead of guessing; the naive prompt gives no such guarantee. Read the pipeline as "verdicts you can check", not "verdicts that
are more often right".

Other limits to keep in mind: the 14-PR gold set has no `missing` labels (every "missing" result comes from synthetic removals,
which cover omissions only), the labels are single-annotator and were drafted by Claude, and scope-creep flags have low
precision (0.25 at the default threshold). Details are in the Benchmark and "Where it fails" sections.

## How it works

1. **Ingest** the PR through the GitHub API; PR and issue text is treated as untrusted data.
2. **Split** the ask into requirements (rule-based; weak on free-form prose, see below).
3. **Retrieve** candidate hunks per requirement. The default is IDF word overlap (no model files). A CodeBERT cross-encoder
   we trained (`bench/train_relevance.py`) is optional: no better at retrieval (table below); end to end its point estimates are slightly better than lexical, but the intervals overlap.
4. **Judge** each requirement on its top-5 hunks with an LLM (Gemini / Groq free tiers), JSON-only, temperature 0.
5. **Verify** deterministically: every cited hunk must exist and every quoted line must be an added line of it. Otherwise the
   verdict is downgraded to `unclear`. Evidence in the report is therefore real diff text.

`--local` skips the judge and uses only our trained models. In hybrid mode the PR text is sent to the judge provider;
free Gemini terms allow Google to train on it, so use public repos only.

## Benchmark

Fault injection with labels known by construction, plus a small gold set. Numbers below are generated from
`bench/results/*.json` by `bench/make_results_md.py`; nothing here is typed by hand.

<!-- RESULTS:START -->
Gold set: 14 PRs. Labels were drafted by Claude, approved by the owner without changes, then cross-checked by Claude, who changed 5 (docs/GOLD_CHANGES.md). Single annotator; no second labeller.
Faults: all hunks a requirement points at are removed; controls share no hunks with the fault.

| variant | done precision | done recall | abstained | faults no longer 'done' | 95% CI | faults -> 'missing' | false alarms | judge errors |
|---|---|---|---|---|---|---|---|---|
| ours-only (trained models) | 0.917 | 0.943 | 4 | 3/32 | 0.03-0.24 | 0/32 | 1/26 | n/a |
| hybrid: our top-5 hunks + LLM judge + our verifier | 0.966 | 0.824 | 5 | 21/28 | 0.57-0.87 | 15/28 | 1/19 | 0 |
| hybrid ablation: judge sees all hunks (no retrieval) | 0.964 | 0.844 | 7 | 21/27 | 0.59-0.89 | 16/27 | 2/18 | 0 |
| hybrid ablation: no verifier | 0.97 | 0.821 | 0 | 19/31 | 0.44-0.76 | 15/31 | 1/26 | 0 |
| hybrid ablation: lexical word-overlap retrieval instead of our CodeBERT retriever | 0.96 | 0.8 | 9 | 18/24 | 0.55-0.88 | 10/24 | 3/16 | 0 |
| hybrid: lexical retrieval + `--escalate` (top-12 second pass) | 0.964 | 0.818 | 6 | 19/27 | 0.52-0.84 | 11/27 | 3/18 | 0 |
| hybrid: lexical retrieval + unchanged context lines shown to the judge (`--context`) | 0.967 | 0.879 | 6 | 19/29 | 0.47-0.80 | 13/29 | 3/23 | 0 |
| naive baseline: one prompt, whole PR, no retrieval or verifier | 1.0 | 0.744 | 0 | 22/29 | 0.58-0.88 | 20/29 | 2/28 | 0 |

Caveats: faults are injected only where the baseline said 'done', so denominators differ per row;
gold base rate of 'done' is 39/42 = 0.93, so precision must be read against 0.93; the gold set has no 'missing' labels, so every
'missing' result comes from synthetic removals (omissions only); judge calls were mostly Groq gpt-oss-120b. Rows 'lexical', '--escalate' and '--context' were recomputed from cached judge answers under the added-lines-only verifier (the default since DECISIONS w); the CodeBERT hybrid and no-retrieval rows were recomputed the same way (CodeBERT identical to its earlier numbers; no-retrieval moved slightly). Rows without a verifier (naive, no-verifier ablation) and the ours-only row (trained models, no LLM) do not depend on that rule, so every row is now on the same footing.

### Large PRs (4 PRs, 13 requirements; labels by Claude, NOT human-reviewed; tiny sample)

| variant | done precision | done recall | abstained | faults no longer 'done' | 95% CI | faults -> 'missing' | false alarms | judge errors | confusion gold x pred [done,partial,missing,unclear] |
|---|---|---|---|---|---|---|---|---|---|
| large PRs (36-98 hunks): top-5 + verifier | 1.0 | 0.778 | 0 | 4/7 | 0.25-0.84 | 2/7 | 2/8 | n/a | {'done': [7, 0, 2, 0], 'partial': [0, 1, 0, 0], 'missing': [0, 0, 3, 0]} |
| large PRs: judge sees all hunks (prompt is length-capped) **(INVALID: 7 judge calls failed, HTTP 413/429)** | 1.0 | 1.0 | 7 | 4/5 | 0.38-0.96 | 2/5 | 0/6 | 7 | {'done': [5, 0, 0, 4], 'partial': [0, 0, 0, 1], 'missing': [0, 0, 1, 2]} |
| large PRs: top-5, no verifier | 1.0 | 0.778 | 0 | 4/7 | 0.25-0.84 | 2/7 | 2/8 | n/a | {'done': [7, 0, 2, 0], 'partial': [0, 1, 0, 0], 'missing': [0, 0, 3, 0]} |

### Large PRs, extended set (16 PRs, 66 requirements; lexical retrieval + verifier; labels drafted by Claude, NOT human-reviewed)

| variant | done precision | done recall | abstained | faults no longer 'done' | 95% CI | faults -> 'missing' | false alarms | judge errors | confusion gold x pred [done,partial,missing,unclear] |
|---|---|---|---|---|---|---|---|---|---|
| lexical top-5 + verifier | 1.0 | 0.481 | 7 | 23/25 | 0.75-0.98 | 12/25 | 2/14 | 0 | {'done': [25, 19, 8, 6], 'partial': [0, 1, 1, 1], 'missing': [0, 0, 5, 0]} |
| lexical + `--escalate` (top-12 second pass) | 1.0 | 0.673 | 7 | 25/35 | 0.55-0.84 | 14/35 | 1/23 | 0 | {'done': [35, 11, 6, 6], 'partial': [0, 1, 1, 1], 'missing': [0, 0, 5, 0]} |

Why top-5 recall is low here (offline check, DECISIONS ac): 7 of the 8 gold-`done` requirements judged `missing` had no gold hunk in the top-5 retrieved hunks (a retrieval miss on a big PR); 15 of the 19 judged `partial` did have it, so there the judge is stricter than the single-annotator label.
With `--escalate` recall rises from 25/52 to 35/52 (gold-`done` requirements the judge decided on, judged done) (the done-to-missing cases fall 8 to 6, done-to-partial 19 to 11), with no false 'done' on the 7 gold-missing ones. Fault-to-'missing' did not improve (14/35 vs 12/25; the intervals overlap). The two rows have different fault denominators, so compare the confusion matrices, not the fractions.

### Retrieval only: is the right hunk in the top k? (124 gold requirements, 35 PRs; no LLM involved)

| retrieval | hit@1 | hit@3 | hit@5 (95% CI) | hit@5 on PRs with 10+ hunks |
|---|---|---|---|---|
| lexical (IDF overlap) | 0.532 | 0.806 | 0.879 [0.81, 0.93] | 0.77 |
| lexical, full hunk text | 0.556 | 0.839 | 0.863 [0.79, 0.91] | 0.721 |
| bm25 | 0.589 | 0.774 | 0.815 [0.74, 0.87] | 0.639 |
| bm25, full hunk text | 0.597 | 0.798 | 0.847 [0.77, 0.9] | 0.689 |
| fusion lexical+bm25 | 0.556 | 0.806 | 0.871 [0.8, 0.92] | 0.754 |
| bm25 + named identifiers/paths (full text) | 0.653 | 0.806 | 0.863 [0.79, 0.91] | 0.721 |
| lexical + named identifiers/paths | 0.597 | 0.815 | 0.879 [0.81, 0.93] | 0.77 |
| CodeBERT cross-encoder (ours) | 0.484 | 0.677 | 0.839 [0.76, 0.89] | 0.689 |
| fusion CodeBERT+lexical | 0.508 | 0.774 | 0.887 [0.82, 0.93] | 0.77 |

Random ranking would reach hit@5 = 0.58 overall (most gold PRs are small) and 0.219 on the large ones, so only the large-PR column discriminates, and with n=61 one requirement is 2 points. The large-PR labels were drafted by Claude and are not reviewed by the owner. CodeBERT rows appear only if the last run had torch; no gold PR was in the CodeBERT training set. Variants with identifier boosting use identifiers the requirement names verbatim (backticked names, paths, snake_case/camelCase; weights fixed before looking at results). Differences of a few points are within noise: treat the best variants as candidates, not established gains.
<!-- RESULTS:END -->

## Example report

![Score, breakdown and diff map](docs/report-overview.png)
![Evidence viewer: the exact diff lines behind a verdict](docs/report-evidence.png)
![Unmapped changes: code no requirement claims, listed but not scored](docs/report-unmapped.png)


`docs/demo_report.html` (open it in a browser) is a real audit of a public, MIT-licensed PR, built from saved judge
responses, not a live run. The PR was chosen only because the saved responses cover all its requirements and its repo has
a permissive license. Requirement 4 ("run pytest ...") shows how execution requirements are handled: a diff cannot show that a command was run, so it is marked UNCLEAR ("needs execution or CI evidence") and left out of the score, and the report says so on its first screen. Unmapped changes are listed there but, since flag precision is low, they no longer change the score. Regenerate it with `python bench/demo_from_cache.py`.

## Cost of one audit

One judge call per requirement. On the 24 gold PRs (median 3 requirements, max 7) an audit is about 4K input tokens
at the median and 14K at the maximum (estimated as characters / 4; `bench/cost_per_pr.py`). At the Groq free tier's
roughly 8K tokens per minute that is under a minute for a typical PR and about two minutes for the largest here.
PRs with long asks (dozens of requirements) will take proportionally longer and can hit the daily limit.

## Audit local work, no PR needed

Pushed straight to `main`, or reviewing what an agent just did? Put the prompt you gave it in a text file and audit the
commits:

```
pr-audit local prompt.txt --base main~3 --head HEAD --retrieval lexical --html report.html
```

`--head ''` audits the uncommitted working tree against `--base`, including new untracked (non-ignored, text, under 200 KB) files such as modules an agent just created. It uses plain `git diff` (refs are validated; no shell)
and the same retrieval, judge and verifier as a PR audit. Nothing leaves your machine except the hunks sent to the judge.

**One real run (this repo's own Phase-1 commits, 6 requirements, labels frozen before the run).** The tool agreed with my labels on 2 of 6.
On R4 and R5 it said *missing* although the work exists: retrieval did not surface those hunks (they showed up under "Unmapped changes"). On R3 and R6 it said
*done* where I had said *partial*; for R3 its reasoning misread the score formula. Same annotator wrote both sides, one run, so this is a demo of the failure modes,
not a measurement. Details: `docs/DECISIONS.md` (aj), report in `docs/real_runs/phase1_report.md`.

## Web app

```
pr-audit serve
```

Opens a local app (http://127.0.0.1:8765): paste a PR URL or pick local commits, add the ask, and watch each requirement resolve live (status, reason, cited hunks, judge tokens used). The finished audit opens as the full evidence report in the same page, with Markdown/JSON downloads, a history of past runs, and the saved example report. Runs are stored under `.pr-audit/` (gitignored).

- Standard library only; binds to 127.0.0.1; API calls need the session cookie and a local Host header, so other websites cannot drive your API keys. One audit at a time, to protect the free-tier quota.
- Same pipeline as the CLI (`pipeline.py`): lexical retrieval, LLM judge, verifier. "Wider search" is the experimental `--escalate`; "Show unchanged context" is measured but not an established gain (higher recall, more false alarms; docs/DECISIONS.md y).
- Checked by 68 Python tests (whole suite) (lifecycle, auth, one-at-a-time, local-repo run with a stub judge) and a headless-DOM UI smoke test (`node tests/ui/smoke.js`, needs `npm install jsdom`). The author looked at the Example report, How it works, History and New audit screens in Chrome in the dark and light themes (layout fine); no live audit has been run through the UI yet, so if something looks off, open an issue.

## HTML report

`pr-audit run <PR_URL> --retrieval lexical --html report.html` also writes one self-contained HTML file: the score, a
step-by-step breakdown of how it was computed (done = 1, partial = 0.5, missing = 0, with unmapped changes listed but not scored), a map of which hunks back which requirement, and for every verdict the exact diff lines the judge quoted
(verified to exist in the hunk). No network, no external assets; PR text is rendered as text, never as HTML.

## Where it fails (read this before trusting a number)

- **Our trained models cannot judge a requirement inside one PR.** The relevance model learned to tell whether a hunk
  belongs to a PR, not whether it satisfies a requirement. Alone it catches almost no removed requirements, and its
  "done" precision is no better than always answering "done" (see the base-rate line under the table). Supervising it with commit-message to hunk mappings did not fix this
  (within-PR AUC 0.502). The first version of this project shipped on that model and reported a falsely perfect score.
- **So the judge is an LLM.** Our parts are retrieval, the verifier, and the benchmark. The verifier's benefit over no
  verifier is not statistically established (intervals overlap). Retrieval's accuracy benefit over showing all hunks is
  also not established on small PRs; on large PRs it is needed to fit the free-tier token limit (the all-hunks run hit
  HTTP 413/429 on Groq), which is a cost argument, not an accuracy one.
- **Scope-creep flags are low precision.** On the 14-PR gold set (40 non-test/doc hunks, 7 labelled creep, base rate 0.17),
  flagging at the default threshold (0.5) gives precision 0.25 and recall 1.0; a stricter 0.2 gives 0.42 and 0.71
  (`bench/eval_creep.py`). With 7 positives and the threshold looked at on the same data, treat these as a rough
  guide: the flags are candidates for a human to look at, not findings.
- **The gold set is tiny and single-annotator.** 14 PRs plus a large-PR set (16 PRs, 66 requirements scored by the extended lexical run above; an older table covers the first 4; none of the large set is reviewed by the owner).
  Labels were drafted by Claude; the owner approved the 14-PR draft unchanged, and a later cross-check by Claude
  still found 5 wrong labels (docs/GOLD_CHANGES.md), which shows how weak "approved" is. The judge is also an LLM, so
  errors may be correlated. After the fixes the 14-PR set has no `missing` labels at all.
- **Clean-set precision/recall say little.** After the label fixes the 14-PR set has only 3 requirements that are not
  "done", so "false done" rates there rest on a handful of items. The fault-injection columns (labels known by
  construction) are the main evidence; they cover omissions, not partial implementations.
- **Fault injection undercounts.** Removing the hunks a label points at does not always remove the requirement
  (duplicate files, requirements satisfied elsewhere), so catch rates are likely underestimates by an unknown amount.
- **Requirement splitting is weak.** Checklists work; prose and issue templates produce non-requirements. Measured on
  the gold PRs by `bench/eval_splitter.py` (`bench/results/splitter.json`): about 7 in 8 outputs that gold covers are
  real requirements after the noise rules (93 of 107 matched outputs, 0.87). That score is in-sample (the rules,
  including the later ones for definition-of-done templates, environment key/values and emoji "How to reproduce" headings,
  were written after reading those PRs), so expect worse on new PRs. Lists of "possible approaches" are flagged optional and a
  missing option is not counted as a gap.
- **English, public repos only.** Non-English asks are mostly `unclear`. Judging used mostly Groq gpt-oss-120b because
  the Gemini free quota ran out repeatedly.
- **Requirements about running something are not judged.** "Run pytest" or "CI must be green" cannot be proven from a diff, so they come back `unclear` ("needs execution or CI evidence"). The benchmark scripts call the judge directly and do not apply this rule.
- **Big PRs are under-claimed.** (A qualitative recheck of the 27 disagreements is in `docs/GOLD_RECHECK.md`: about 5 retrieval misses, about 9 generous or wrong labels, about 6 possibly caused by the judge seeing only part of very large hunks.) On the 16-PR large set recall on true `done` is 0.48 [0.35, 0.61] with no false `done`: 7 of 8 "missing" calls were retrieval misses (right hunk not in the top 5), and the judge calls `partial` more often than the drafted labels do.

## Not measured yet

- Partial implementations: a 14-case run removed one of a requirement's hunks and only 3 of 14 verdicts changed, but the remaining hunks may still satisfy the requirement, so it says little either way.
- Real coding-agent PRs with the original prompt as the ask (`docs/REAL_PR_COLLECTION.md` has the protocol).
- Owner review of the gold labels (`bench/gold/REVIEW.md`, `bench/apply_review.py`); two independent annotators.
- A live GitHub Action run; the CodeBERT retriever end to end under the current verifier rule.

Design history and every negative result: `docs/DECISIONS.md`.

## GitHub Action (experimental)

`action.yml` + `examples/pr-audit.yml` run the audit on each PR and comment the report. It needs no model files
(lexical retrieval) but needs a free Groq or Gemini key as a repo secret. **It has not been run on a live PR yet.** Optional input `ask-file` (a path in the checked-out repo) audits against the prompt you gave the agent instead of the PR text. For real use pin the Action to a release tag or a full commit SHA, not `@main`.
Each run also uploads the full HTML report (score breakdown + evidence viewer) as a workflow artifact named
`pr-intent-audit-report`. Fork PRs get no secrets, so they are skipped.

## Train the models yourself

The trained weights are not in this repo (`models/` is gitignored); the data is mined from public PRs on your own
machine with your own `GITHUB_TOKEN`. A 4 GB GPU (RTX 3050) is enough. Mining and training are resumable.

```
pip install -r bench\requirements-train.txt
python bench\mine.py                 # merged public PRs that close an issue -> bench/data/bundles.jsonl
python bench\mine_deepen.py          # more PRs from the same repos (hard negatives)
python bench\mine_commits.py         # commit -> hunk supervision (did not help within-PR, kept for the record)
python bench\mine_gold.py            # acceptance-criteria PRs for the gold pool
python bench\train_relevance.py      # CodeBERT cross-encoder -> models/relevance
python bench\train_verdict.py        # verdict + scope-creep classifiers -> models/verdict.joblib
```

Without `models/`, use lexical retrieval (the default quick start): `pr-audit run <PR_URL> --retrieval lexical`. It needs a free Groq or Gemini key in `.env`. On retrieval alone lexical is at least as good as CodeBERT (table above). End to end under the same verifier rule, CodeBERT's point estimates are a little better (faults called `missing` 15/28 vs 10/24, false alarms 1/19 vs 3/16, abstained 5 vs 9), but the intervals overlap heavily on 42 requirements, so no advantage is claimed.

## License

MIT, see `LICENSE`. Benchmark data is derived from public GitHub PRs; it is mined locally and not redistributed here
except short requirement excerpts and hunk ids in `bench/gold/`.

License status of that data (`bench/license_audit.py`, `bench/results/licenses.json`): 16 of the 28 repos behind the gold PRs
have a permissive license (MIT, Apache-2.0, BSD); 12 have none, an unrecognised one, or GPL. The excerpts are short and no
code is redistributed in `bench/gold/`, but the 12 should be treated as a known gap. New mining (`bench/mine_large.py`) keeps
only permissive repos, and the published demo report uses one.

## Reproduce

```
python -m venv .venv && .venv\Scripts\activate && pip install -e .[dev]
copy .env.example .env      # add GEMINI_API_KEY and/or GROQ_API_KEY, GITHUB_TOKEN
python bench\eval_gold.py                 # ours-only
python bench\eval_gold_llm.py             # hybrid; add: all | noverify | large
python bench\make_results_md.py           # regenerates docs/RESULTS.md and the table above
pytest
```
