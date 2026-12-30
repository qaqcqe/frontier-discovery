# Run contract, version 3 (legacy-compatible)

Write a UTF-8 JSON object. Use a new authorized output path; the writer refuses to replace existing files. Record only public/sanitized URLs and non-sensitive evidence: never save cookies, auth headers, signed URLs, API keys, user credentials, or personal data. The validation checks for some credential-bearing URL forms but is not a secret scanner. Review all free-text fields and legacy imports before sharing. IDs may be supplied by user/registry; use clear stable problem and blocker IDs. Example shape (values illustrative, not evidence):

```json
{
  "run_id": "RUN-2026-01-01-01",
  "observed_on": "2026-01-01",
  "problem_id": "PRB-EXAMPLE",
  "target": "Observable capability",
  "blockers": [{"id":"BLK-EXAMPLE","stage":"feasibility","layer":"framework","description":"Missing capability","status":"open"}],
  "budget": 10,
  "queries": [{"pass":"baseline","query":"Actual query","urls":["https://example.org/result"]}],
  "findings": [{
    "name":"Project name",
    "key":"Stable project identifier such as github:owner/repo or domain:example.org/product",
    "url":"https://example.org/project",
    "aliases":[],
    "blockers":["BLK-EXAMPLE"],
    "mechanism":"short reusable approach category",
    "fit":"partial",
    "status":"documented",
    "evidence":[{"url":"https://example.org/project","access":"opened","quality":"primary","claim":"Paraphrase of the actual evidence","retrieved_on":"2026-01-01"}],
    "capability":"What exists, as evidenced",
    "limits":"What is not established or incompatible",
    "rights":"unknown",
    "next_check":"How to verify exact compatibility without assuming it"
  }],
  "gaps":["What remains unknown"],
  "stop_reason":"coverage",
  "exception_question":"After early results, the next unresolved question"
}
```

Use `fit`: direct, partial, analogue, background. Use `status`: listing, documented, prototype, released, archived, migrated, unavailable, unknown, tested. Only choose tested if real execution is recorded in evidence and an actual result is included. `access`: opened, snippet, blocked, executed; `quality`: primary, secondary, weak. Evidence claims must be concise factual paraphrases. Primary evidence is an author/maintainer/publisher artifact or official documentation; it is not automatically true. A source URL must occur in query trace or be reached from a listed URL (record the followed URL in the appropriate trace entry). Never equate product announcement and shipped functionality.

For blocked, no-result or limited runs, include unsupported gaps, use `stop_reason`: budget, access, coverage, or no_results. All passes are mandatory for standard runs; if a pass cannot run, report partial, do not invent trace entries. Each pass needs at least one real query; default minimum 10 total distinct queries, including at least two non-English searches if the target is region-specific and the relevant language differs from English. The checker tests structure/trace coverage, not whether a tool was actually called or whether evidence is true; verify the source separately.

Identity keys are exact and namespaced. New identities are allocated deterministic hashes from the key; existing matched identities retain their IDs on updates. A different mechanism within an existing product is a separate capability, not a duplicate project. Never use a homepage alone as an alias for unrelated projects; avoid matching by similar names. If project migration is established, explicitly add the old URL and key as aliases (`aliases` accepts URLs or namespaced keys). Do not use unconfirmed aliases. A refresh always appends an observation. By default, different wording is an observation, not proof that the world changed. New facts filling a previously empty/unknown snapshot field record ENRICHED, not UPDATED. To assert an actual change, add a finding-level array `confirmed_changes` with entries such as `{"field":"status","previous":"prototype","new":"released","reason":"Maintainer announces the first release","evidence_url":"https://example.org/release"}`. Field must be a snapshot field, previous must exactly match the saved value, new must match the incoming finding, and evidence must be opened primary evidence in the finding. Explain whether this is an external event or correction of old evidence; do not infer when it occurred from retrieval date. Only confirmed changes update known snapshot fields. New keys and URLs can be recorded as aliases without changing the canonical URL until change evidence is supplied. Unknown facts in a refresh do not overwrite established facts. A candidate from an inaccessible source may remain an observation, not a confirmed change.

The validator reports distinct mechanism labels as a diagnostic, not a measure of real diversity. For evaluation, independently group implementation descriptions into equivalent underlying techniques; do not reward paraphrase.

Per-blocker coverage counts only relevant findings with opened primary evidence. A zero-coverage blocker is a warning and must remain visible, not be removed. Structural coverage or a single candidate does not establish resolution. Closed/resolved requires actual execution evidence in a linked finding; this is ordinarily outside a discovery-only run.

## Deep extension (backwards compatible)
Add `"research_mode":"deep"` and a `depth` object. The following shape is illustrative (not real evidence); its root stop_reason would be access because Q1 is partial. Use 1-based query indices; every URL in the trail must appear in a query's URLs, including opened follow-up URLs actually reached. A trail step can reference an earlier step through `parent` to show the evidence chain. Include at least one question per critical blocker. Keep questions narrow and concrete; "supported" means the exact proof condition is met, not the whole blocker closed.

```json
{
  "research_mode": "deep",
  "depth": {
    "status": "complete",
    "questions": [
      {"id":"Q1","blocker_id":"BLK-EXAMPLE","question":"Which upstream data produces this field?","proof_needed":"Identify the producer and a concrete artifact linking producer to the field","state":"partial","trail_ids":["T1","T2"],"remaining":"No public upstream attribution found","next_action":"Request authorized dataset provenance from maintainer"}
    ],
    "rounds": [
      {"id":"R1","phase":"survey","questions":["Q1"],"query_indices":[1,2,3],"trail_ids":["T1"],"trigger":"Initial user question","outcome":"Vendor claim located"},
      {"id":"R2","phase":"drill","questions":["Q1"],"query_indices":[4,5],"trail_ids":["T2"],"trigger_from":"R1","trigger":"Claim lacks upstream attribution","outcome":"Schema located; origin missing"},
      {"id":"R3","phase":"drill","questions":["Q1"],"query_indices":[6,7],"trail_ids":["T3"],"trigger_from":"R2","trigger":"Field has no producer metadata","outcome":"Authority documentation confirms an access boundary"},
      {"id":"R4","phase":"challenge","questions":["Q1"],"query_indices":[8,9,10],"trail_ids":["T4"],"trigger_from":"R3","trigger":"Test alternate source family","outcome":"Independent implementation does not prove vendor source"}
    ],
    "trail": [
      {"id":"T1","url":"https://example.org/project","kind":"claim","access":"opened","quality":"primary","locator":"Feature description","observation":"Publisher states an output exists"},
      {"id":"T2","parent":"T1","url":"https://example.org/schema","kind":"contract","access":"opened","quality":"primary","locator":"Field definition, version 1","observation":"Contract specifies the field but not producer"},
      {"id":"T3","parent":"T2","url":"https://example.org/terms","kind":"constraint","access":"opened","quality":"primary","locator":"Access terms","observation":"Details require an entitled account"},
      {"id":"T4","parent":"T3","url":"https://example.org/alternative","kind":"implementation","access":"opened","quality":"primary","locator":"Source file and symbol","observation":"Separate implementation, not vendor provenance"}
    ],
    "review":{"mode":"self","checks":[{"question":"Does another mechanism explain the output?","disposition":"checked","trail_ids":["T4"],"result":"Alternative is not proof of vendor provenance"}]}
  }
}
```

Question `state`: supported, partial, refuted, blocked, unresolved. For supported/refuted require at least one concrete opened primary or executed trail artifact (not claim/snippet alone); set `remaining` and `next_action` even for bounded conclusions, e.g. "no further verification in this scope." For partial/blocked/unresolved explain specifically what remains and why and the next feasible/authorized action. Question trail IDs may refer to multiple artifacts.
Trail `kind`: claim, implementation, contract, dataset, upstream, constraint, release, issue, test_report, independent_use, counterexample, probe. Use the existing access and quality enums, and exact locator (path, section, field or observed result, not an invented line). For executed probes add `method` and `result` (what was observed, including failures); no secrets or personal data. Opened concrete artifact does not mean executed. A README-only implementation or abstract-only test report is downgraded to claim-level evidence, not counted as concrete. A directory listing demonstrates file presence only, never record content.
Round `phase`: survey, drill, challenge. For every drill/challenge supply `trigger_from` as the ID of an earlier round and a specific fact/observation from that round in `trigger`. Round order must be causal; each references real queries and/or newly inspected trail steps. At least two drill rounds, followed by challenge, for completed deep runs. Every blocker has a question. Assign each search query to exactly one round; assign each trail step to exactly one owning round, while question/review references may reuse them. A trail child must be observed in its parent's round or later. Don't invent round ordering, triggers, artifacts or access modes to satisfy the checker.
Review `mode`: independent, self, unavailable; checks include disposition checked, blocked, open; record actual evidence for checked, explain limits for open/blocked. If independent, include `reviewer_ref` identifying the actual review trace or agent. Do not imply cross-model review without actual reviewer access.
`depth.status`: complete (process complete; some external blockers may remain) or partial (budget/access prevents completing the process). A partial run must use stop_reason budget/access/no_results, include gaps, and not claim completion. Missing mental-model passes or incomplete query count on such a genuinely interrupted deep run are warnings, never a reason to fabricate activity. A completed run with stop_reason coverage requires all questions supported or refuted for their exact scope; otherwise use budget/access/no_results and explain the remaining dependency. This does not imply blockers are solved. Keep historical standard run compatibility; `--require-deep` rejects a missing declaration or missing depth structure. Never mislabel a deep request as standard.

The registry stores deep question/round/negative evidence history with each problem observation; individual findings retain their existing stable IDs. A new detail is enrichment or another observation, not a change in the world. Failed checks guide future work.
