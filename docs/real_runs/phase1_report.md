# PR Intent Audit

**PR:** local:pr-intent-audit@9b375b4..0a02217  
**Title:** pr-intent-audit: 9b375b4..0a02217  
**Ask source:** agent_prompt  
**Rank:** 67/100 (significant gaps)

**Verified verdicts:** 6 of 6 requirements; the score covers only those.

## Requirements

| # | Requirement | Verdict | Relevance | Evidence |
|---|---|---|---|---|
| 1 | Verify evidence against added lines only. | DONE | 0.65 | `src/pr_audit/verify.py:12-28` (0.65) |
| 2 | Include untracked files in local audits. | DONE | 0.52 | `src/pr_audit/local.py:22-55` (0.52) |
| 3 | Fix score inflation caused by unclear requirements. | DONE | 0.30 | `src/pr_audit/report.py:10-18` (0.30) |
| 4 | Remove scope-creep penalties. | MISSING | 0.33 | The provided hunks only update documentation, a demo HTML report, and unrelated requirement classification tests, without modifying the underlying scoring logic to remove scope-creep penalties. |
| 5 | Report requirement truncation. | MISSING | 0.55 | The code changes only include a test file and documentation updates, but do not include the implementation of requirement truncation reporting. |
| 6 | Distinguish code evidence from test-execution evidence. | DONE | 0.50 | `src/pr_audit/requirements.py:98-115` (0.50)<br>`src/pr_audit/audit.py:121-130` (0.38) |

## Asked vs changed

**1. DONE** - Verify evidence against added lines only.
- `src/pr_audit/verify.py:12-28` (relevance 0.65)
  - `ADDED_ONLY = True`
  - `def _lines(h: Hunk, added_only: bool) -> list[str]:`
  - `return list(h.added) if added_only else h.added + h.text.splitlines()`
- judge: The verifier implementation sets `ADDED_ONLY = True` by default and restricts evidence matching in `_lines` to `h.added` when `added_only` is set.

**2. DONE** - Include untracked files in local audits.
- `src/pr_audit/local.py:22-55` (relevance 0.52)
  - `+     if not head:                       # working tree: brand-new files (an agent's new modules) are untracked and invi`
  - `+         out += _untracked_diff(repo)`
- judge: The code appends diffs of untracked non-ignored files to local working tree audits using a helper function.

**3. DONE** - Fix score inflation caused by unclear requirements.
- `src/pr_audit/report.py:10-18` (relevance 0.30)
  - `+     n_dec = sum(1 for r in a.reqs if r.status != "unclear" and not (r.optional and r.status == "missing"))`
  - `+     out += [f"**Verified verdicts:** {n_dec} of {len(a.reqs)} requirements; the score covers only those."`
- judge: The score calculation in report.py now excludes requirements with an 'unclear' status, preventing score inflation.

**4. MISSING** - Remove scope-creep penalties.
- The provided hunks only update documentation, a demo HTML report, and unrelated requirement classification tests, without modifying the underlying scoring logic to remove scope-creep penalties.

**5. MISSING** - Report requirement truncation.
- The code changes only include a test file and documentation updates, but do not include the implementation of requirement truncation reporting.

**6. DONE** - Distinguish code evidence from test-execution evidence.
- `src/pr_audit/requirements.py:98-115` (relevance 0.50)
  - `+ def requirement_kind(text: str) -> str:`
- `src/pr_audit/audit.py:121-130` (relevance 0.38)
  - `+         if requirement_kind(t) == "execution":`
  - `+             status, ev, note = "unclear", [], "needs execution or CI evidence (a diff cannot show that something was r`
- judge: The code introduces a `requirement_kind` check to identify requirements requiring test-execution or CI evidence and marks them as unclear, recognizing that diffs only provide code evidence.

## Unmapped changes

Hunks (excluding tests/docs) that no requirement claims. They may be scope creep or needed supporting work; not scored.
- `action.yml:10-19` (best relevance to any requirement 0.0)
- `action.yml:30-41` (best relevance to any requirement 0.0)
- `bench/demo_from_cache.py:34-43` (best relevance to any requirement 0.0)
- `bench/demo_from_cache.py:51-57` (best relevance to any requirement 0.0)
- `bench/make_results_md.py:27-33` (best relevance to any requirement 0.18)
- `bench/make_results_md.py:47-53` (best relevance to any requirement 0.18)
- `bench/results/gold_eval_llm_lexical_context_top5.json:1-310` (best relevance to any requirement 0.19)
- `bench/results/gold_eval_llm_lexical_escalate_top5.json:1-310` (best relevance to any requirement 0.19)
- `bench/results/gold_eval_llm_lexical_top5.json:1-310` (best relevance to any requirement 0.19)
- `bench/results/gold_eval_llm_naive.json:1-34` (best relevance to any requirement 0.0)
- `bench/results/gold_eval_llm_naive.json:283-313` (best relevance to any requirement 0.1)
- `bench/results/partial_fault.json:1-24` (best relevance to any requirement 0.21)
- `examples/pr-audit.yml:15-24` (best relevance to any requirement 0.35)
- `src/pr_audit/audit.py:11-17` (best relevance to any requirement 0.21)
- `src/pr_audit/audit.py:41-47` (best relevance to any requirement 0.09)
- `src/pr_audit/audit.py:88-94` (best relevance to any requirement 0.09)
- `src/pr_audit/audit.py:152-177` (best relevance to any requirement 0.27)
- `src/pr_audit/html_report.py:32-38` (best relevance to any requirement 0.24)
- `src/pr_audit/html_report.py:246-252` (best relevance to any requirement 0.27)
- `src/pr_audit/html_report.py:271-277` (best relevance to any requirement 0.27)
- `src/pr_audit/html_report.py:291-297` (best relevance to any requirement 0.45)
- `src/pr_audit/html_report.py:299-305` (best relevance to any requirement 0.45)
- `src/pr_audit/html_report.py:374-380` (best relevance to any requirement 0.45)
- `src/pr_audit/report.py:30-38` (best relevance to any requirement 0.45)
- `src/pr_audit/requirements.py:70-80` (best relevance to any requirement 0.21)
- `src/pr_audit/verify.py:36-42` (best relevance to any requirement 0.42)
- `src/pr_audit/verify.py:52-61` (best relevance to any requirement 0.42)

## Whole-PR verdict (classifier)


## How the rank was computed

- coverage 0.67 over 6 decided requirement(s) -> 67
- 27 unmapped change(s) listed for a human to review; they do not change the score

## Honesty notes

- Hybrid mode: an LLM judges each requirement on our top-ranked hunks and our verifier rejects any verdict whose cited hunks or quotes do not exist (downgraded to UNCLEAR). Local mode uses only our small trained models, which cannot judge within-PR requirements (see docs/RESULTS.md). Benchmarks use unreviewed labels.
- Evidence is extractive: every line shown exists in the cited hunk.
- This tool never approves or blocks a merge.

_mode: hybrid (judge providers: gemini, groq; PR text is sent to them); retrieval: lexical word overlap_
