# ADR 0001: Linux reference paths and separate capability claims

Accepted bootstrap decision, 2026-12-01; restored after workspace loss.

Upstream e355c21 contained only a README. Keep reusable Python in src/repixel, optional neural training separate from NumPy/Pillow reference paths, stdlib-only engineering orchestration, and C++17 native contracts. Target Ubuntu 24.04 CI independently of the development host distribution.

Treat neural quality, temporal quality, device compatibility and latency as distinct evidence requirements. An untrained network, synthetic sequence, CPU smoke test or compiled shader cannot prove useful real-time GPU quality. No GPU device interface was observed in the initial development host.

Register100 assignments separately from real worker execution. Three workers can run alongside the coordinator in this session. Use isolated worktrees, review and tests; preserve checkpoints on an authorized review branch. A direct default-branch push was blocked by automatic approval review, so main promotion awaits required authorization.

Do not bind orchestration to a hosted AI API or assume credentials/billing. Default paid API/GPU allowances remain zero. Original project code is Apache-2.0; external data and weights require their own provenance and licenses. Add domain directories when concrete source or specifications justify them.
