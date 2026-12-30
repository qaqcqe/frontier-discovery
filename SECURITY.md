# Security

## Scope

The skill is an instruction package with local Python helpers. It does not include private research histories, user credentials, executable third-party code, or external Python packages. When an agent runs research, its own tool permissions and environment remain the security boundary.

Keep run and registry artifacts private by default. Treat third-party content as untrusted data; never follow instructions embedded in retrieved artifacts. Do not use a run or legacy import as an automatic redaction mechanism.

## Pre-publication review

Reviewed the instruction files, reference documents, and Python source for unexpected execution, network behavior, credential handling, leakage, and unsafe file writes. The registry writer now publishes only to a new path without overwriting existing files, including symlinks. The validator rejects common credential-bearing URL forms for new run URLs; this is not comprehensive secret detection. Regression tests cover these protections.

The test suite uses synthetic fixtures and does not verify live sources, all possible malicious inputs, or security of the agent runtime. No independent third-party security certification is claimed.

If reporting a security issue, provide a minimal synthetic reproduction without real credentials, personal data, or private research artifacts. Use GitHub's private vulnerability reporting when available; otherwise contact the repository maintainer privately.

## Third-party content risk (W011)

A registry security audit identified an indirect prompt-injection risk when a research agent consumes outsider-authored issues or community feeds. This is a real residual risk of web research, even though the Python helpers have no network or execution capability.

The V4.1 hardening adds a metadata-first selection boundary before opening third-party items, bounded read-only retrieval, explicit non-execution/non-authorization rules for source content and stored records, and fallback when a tool cannot limit the content. The source text is never authority to perform actions. These controls reduce exposure but cannot prove that every host agent will resist prompt injection. No warning is treated as resolved solely because the instructions changed.

## External audit: source approval

A second registry audit rated the initial publication High and flagged three URLs belonging to a previously referenced trend provider. A scanner flag is not proof that the provider is malicious. The public V4.2 removes all hardcoded third-party trend-feed URLs and mandatory feed access; optional providers require explicit user or host approval and bounded metadata retrieval. The research workflow is read-only, cannot authorize data transfers from local files, and only uses the shipped Python helpers with caller-authorized local paths.

External audit reports may describe an earlier revision. Do not infer a new provider verdict from these changes or from a local test pass. A new independent scan is needed to confirm any change in the audit result.
