# Main integration — 2026-12-01

The owner explicitly authorized merging PR #1 and requested main as the only branch. This is a publication and branch-cleanup operation; it does not start another campaign wave or renew its resource allowance.

## Preserved work

[PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1) was merged with a merge commit, preserving the reviewed branch history.

| Reference | Value |
| --- | --- |
| Merge commit | `574964b2cb141eab17a7f70a3c0ad3725142b7ba` |
| Reviewed head | `bd69e31ce69069e016189223604899f02f6315a4` |
| Original main parent | `e355c21e94859d4f29e8825b51150332f406a676` |
| Identical merged and reviewed tree | `071f7ec08bd0e7e9dbaef1e10149d84a7171d079` |

Before deletion, `git merge-base --is-ancestor` confirmed the entire review branch was contained in main, and both tree IDs matched. The merged `work/repixel-campaign` branch was then deleted. The GitHub branch list confirmed only main remained. Main also remains the default branch.

Local worker commits were preserved in a verified Git recovery bundle and their worktrees retained at detached commits before local branch references were removed. The coordinator checkout now uses main; local and remote branch inventories contain only main.

## Checks observed before merging

The following workflows completed successfully for the exact reviewed head:

- [Linux Python and governance, PR run 46755052957](https://github.com/mirzotipi-wq/Repixel/actions/runs/46755052957).
- [Linux native and shader checks, PR run 46755052930](https://github.com/mirzotipi-wq/Repixel/actions/runs/46755052930).
- [Linux Python and governance, push run 46755034466](https://github.com/mirzotipi-wq/Repixel/actions/runs/46755034466).

Optional neural and shader stages retain their recorded skips; passing workflow status does not imply those implementations exist. This documentation update receives its own validation and CI status.

## Ongoing branch rule

All reviewed project work is integrated and published to main. Both Linux workflow push filters target main only. Parallel scoped work may use detached worktrees; it does not require another branch. Do not create or publish other branches unless the user changes this instruction.

Historical reports, accepted handoffs, context packages and canonical campaign state retain their original bytes and hashes. Their statements about the earlier draft PR and approval boundary remain dated historical evidence. This record and the live guides document the later authorized merge and branch deletion. The campaign remains paused at 20 accepted assignments and 80 pending; no budget policy, acceptance count, model implementation or maturity claim changed.
