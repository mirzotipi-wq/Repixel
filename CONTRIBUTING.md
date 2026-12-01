# Contributing

RePixel accepts work through focused assignments with reviewable evidence. Read [AGENTS.md](AGENTS.md), [Project status](PROJECT_STATUS.md), and [Handoff](HANDOFF.md) before editing. The complete project mandate is in [Campaign requirements](docs/CAMPAIGN_REQUIREMENTS.md).

## Choose a bounded change

Identify the user-visible or engineering problem, affected source paths, prerequisites, and observable acceptance criteria. Use the registry's permitted scope and an isolated worktree. If the discovery requires changing another worker's files or a shared policy, coordinate the scope change first. A large directory tree, many commits, or a completed report template does not establish useful functionality.

Keep reusable Python code in `src/repixel`. Keep orchestration free of mandatory machine-learning dependencies. Use Linux and target Ubuntu 24.04; native code uses C++17 and CMake. Avoid empty scaffolding and dependencies without a concrete purpose.

## Supply evidence that matches the claim

A behavior change should include focused regression coverage for its real failure mode. A documentation change should verify commands and links. A benchmark claim needs the complete protocol and raw measurements described in [Benchmarks](BENCHMARKS.md). A training claim needs the data and checkpoint evidence described in [Training](TRAINING.md). Do not add tests that merely restate the implementation or rerun broad checks without a remaining risk.

Record exact commands, relevant environment, exit status, result summary, and artifact paths. Disclose skipped, unavailable, historical, and failed checks. If a result is based on a paper, cite the primary paper and label it as an external result. If it is an estimate, identify the assumptions and keep it separate from measurements. Synthetic fixtures and CPU smoke checks must not be described as demonstrated visual quality or GPU performance.

## Report and review

Every executed assignment produces `.agents/reports/agents/NNN.json` and its rendered `.md` counterpart using [report_assignment.py](scripts/report_assignment.py). Populate all required fields in AGENTS. Use `[]` for genuinely absent work; never fill a research or benchmark field with invented activity. Use `independent_agent` only for an actual independently spawned worker. Author completion is scoped to that assignment and does not automatically mark the campaign task accepted.

Include the base commit in the report. Commit your scoped files locally, then send the coordinator the resulting SHA, meaningful check results, limitations, and report paths. The coordinator records the final integration SHA separately so reports do not contain self-referential hashes.

A distinct reviewer must inspect the actual change, verify applicable gates, and record evidence tied to the report. Failing gates block promotion until corrected or explicitly retained as unresolved work. Policy changes require version control, independent review, passing tests, and a preserved prior version. An improvement proposal cannot silently activate itself.

## Data, dependencies, and hardware

Original project code is Apache-2.0; external material needs its own compatible license and attribution decision. Before downloading data or model weights, record origin, exact version, intended use, license, redistribution conditions, and checksums. Do not include credentials, private information, unlicensed datasets, or unexplained generated binaries in a commit.

Do not spend external API funds or start long GPU training without authorization. Use bounded timeouts, output limits, and resource reservations wherever a concrete execution adapter supports them. Document capability and fallback status honestly. Lack of a GPU is a supported limitation of the development environment, not permission to fabricate latency or compatibility results.

## Integrate and preserve work

The coordinator owns canonical campaign-state updates and integration. Main is the only repository branch. Use detached worktrees for scoped parallel work and send reviewed commit SHAs to the coordinator for integration into main. Do not create or publish additional branches unless the user changes this instruction. Review and test the combined changes before publication, and preserve uncommitted user work.

After integration, synchronize [Changelog](CHANGELOG.md), status, relevant architecture or procedure docs, and the next handoff. Record open defects with reproduction and closure criteria. Lessons must distinguish an observation from an explanation; the cause of the recovered workspace loss remains unestablished.
