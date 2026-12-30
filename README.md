# Frontier Discovery

**Research what others have already managed to do — especially when a product capability is blocked.**

An Agent Skill for deep technical discovery, prior art, source/data provenance, overlooked implementations, public datasets, platform constraints, and cross-domain precedents. It takes an evidence-first, inversion-based approach: find existing mechanisms, investigate why they work or fail, and avoid inventing a solution.

## Install

Using the Skills CLI:

```bash
npx skills add qaqcqe/frontier-discovery
```

To choose the skill and agent explicitly:

```bash
npx skills add qaqcqe/frontier-discovery --skill frontier-discovery -a codex
```

Compatible with agents that support the Agent Skills `SKILL.md` format. Research requires the agent to have suitable authorized search and artifact-inspection tools; the local validation scripts require Python 3.9+ and only the standard library.

## When to use

- A platform, OS, framework, account, region, or data dependency blocks a product capability.
- Existing projects appear to solve a problem, but their mechanism or data provenance is unclear.
- You need overlooked open-source projects, public datasets, partial approaches, experiments, or failures.
- You want to track what has changed since a previous investigation rather than repeat the same report.

## How it works

1. Map the blocker to its product lifecycle stage, technical layer, and desired observable outcome.
2. Survey the official baseline, invert the problem, search the long tail, transfer from adjacent domains, and challenge the initial findings.
3. In deep mode, perform successive adaptive drills into implementation, data lineage, contracts, tests, and constraints.
4. Preserve findings, evidence, unresolved questions, and stable identities in a reusable registry.
5. Validate the run structure and distinguish genuine changes from paraphrases or enrichment.

Modes: **deep** (default), **standard** (explicit quick scan), and **monitor** (recurring technology discovery using approved sources). A valid partial run is not a resolved blocker.

Example prompt:

> Use frontier-discovery to find existing approaches to a regional navigation-data coverage blocker. Trace actual public data sources, schemas, upstream provenance, licenses, and known limitations. Separate evidence from inference; retain stable IDs and open questions. Don't build a solution.

## Local validation

From the repository root:

```bash
python3 scripts/self_test.py
python3 scripts/frontier.py validate RUN.json --require-deep
python3 scripts/frontier.py merge REGISTRY.json RUN.json --out NEW-REGISTRY.json
```

Use a new output file and keep actual run/registry files in a private authorized workspace. The validator checks structural consistency, not truth, source quality, or automatic proof of tool use.

## Security

The Python helpers process local JSON and do not contact the network, fetch remote code, or install dependencies. The skill instructs agents to use authorized research sources, preselect individual relevant third-party artifacts from bounded metadata, treat the selected content as untrusted evidence, and avoid storing secrets or bypassing access controls. See [SECURITY.md](SECURITY.md) for the scope and limitations of the pre-publication review.

## License

[MIT](LICENSE) — copyright (c) 2026 qaqcqe.
