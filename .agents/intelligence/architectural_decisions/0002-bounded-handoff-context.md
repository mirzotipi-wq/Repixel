# ADR 0002: bounded handoffs with linked full evidence

Status: accepted after independent A010 transition review at f6746987dfaaae82b46f5628db5bd8ffb114cb32. The actual full/concise/source/context hashes and checks are recorded in .agents/reports/waves/01_audit.json.

## Observation

The generated Wave 1 handoff already measures 142,163 pretty-printed bytes before its last three reports. The context policy permits at most 32,768 serialized bytes and 8,000 estimated tokens. Full report fields are intentionally preserved in the audit archive; duplicating them into every worker prompt would exceed the declared bounds.

## Decision

Keep the comprehensive machine-generated `wave_NN.json` and Markdown evidence archive. Author a separate concise `wave_NN_context.json` with all required handoff categories: actual completed/partial/failed work; architecture; repository/build/test state; per-subsystem maturity; discoveries, defects, limits, dependencies, risks, lessons; architectural recommendations; and ten specific next assignments with tests and acceptance criteria. Link the comprehensive archive by repository path and SHA256 and identify the source state revision. Independent review must check that the concise document preserves every active blocker and material instruction.

Pass the concise file explicitly as `prior_handoff` to `build_context`. Its entire JSON content must be included unchanged and must satisfy the existing prior-wave readiness and context bounds. No automatic truncation, budget expansion, replacement of the full evidence archive, or promotion from an unaccepted report is permitted. Workers inspect linked full records for their task when needed and record which handoff digest they consumed.

## Tradeoffs and rollback

This introduces one maintained summary and therefore a risk of stale prose. Bind it to the archive digest and state revision, publish both together, and review it at each wave transition. Full records remain authoritative for detailed claims. If the summary is stale or too large, block dispatch and revise it through review; do not silently select a different prior wave. Reverting this ADR leaves the existing fail-closed full-handoff context behavior.

## Validation

The first transition passed the independent A010 review recorded above. For every later transition, the coordinator builds actual contexts for all ten next-wave definitions under the unchanged configured bounds, verifies exact included content and archive hashes, and preserves measured serialized sizes. The wave auditor independently reviews the actual new full archive, concise handoff and context hashes before dispatch. An earlier transition approval cannot approve new artifacts. Research readiness does not override the live campaign resource gate.
