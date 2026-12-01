# Workspace recovery incident — 2026-12-01

The coordinator and independent agents observed that the task repository and original isolated worktrees disappeared during a command-server failure. Commands initially failed before launch; a subsequent inspection from / confirmed the directories were absent. GitHub main remained at the original e355c21 commit because local integration had not yet been pushed. The cause has not been established.

Before the incident, A001 reported 30 passing stdlib tests and A002 reported 21 passing tests. The coordinator's combined pytest run returned 52 passed, 1 failed, and 25 passing subtests. The failure was a 50ms process-timeout test expecting SIGKILL but observing SIGTERM; interpreter startup could consume that allowance. This is recorded as a test synchronization issue, not asserted to be the cause of workspace loss.

Recovery reconstructs source from the agents' original tool inputs, creates fresh commits, and reruns validation. Lost unpushed commit hashes in earlier evidence remain historical references, not links to retrievable GitHub objects. Agents retain their original identities; recovery attempts are not counted as additional independent workers. Reviewed checkpoints will be pushed promptly. No unrelated workspace is modified.
