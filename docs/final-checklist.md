# Final-week checklist

Last update: 2026-12-05. This file records the deadlines in the 1 December
course mail and what is still open after the presentation.

## Deadlines

| Milestone | Date | Status |
|---|---|---|
| Weekly Git check | Sunday 29 November, 23:59 | passed |
| Presentation | Tuesday 1 December | done |
| Last GitHub check: finalize the code and tag `v1.0` | Sunday 6 December | this commit |
| Final report | Tuesday 15 December. One English PDF on Moodle. File name is the class section and group number, for example `EX1_Group3.pdf`. No late submission. | open |

TA: 2250025281@student.must.edu.mo — group form:
<https://v.wjx.cn/vm/rZCQLSE.aspx>

## Still open (with owner)

| # | Item | Owner |
|---|---|---|
| 1 | Name the Moodle PDF with the class section and group number from the course group list, and submit the English report by 15 December | group |
| 2 | Keep `v1.0` on the latest commit after this 6 December check | group |

## Before the final deadline, in order

1. `make verify && make test` — all seven checks must pass (CI does this on every push).
2. `make report` — regenerate both PDFs if any `.tex` changed (requires `tectonic` on PATH).
3. Confirm the report PDF contains the final contribution statement for all four members.
4. `git tag -a v1.0 -m "CS340 final submission" && git push origin v1.0`. The 6 December check moves this tag onto the latest `master` commit.
5. Re-check the group form has the correct repository link.

## What is already done

Documented in `docs/audit.md`: the 34-kernel sweep, four root-cause toggles
(KPTI, Retpoline, transparent hugepages, fault-around), the two-host
macrobenchmark, the batched-`getpid` and hugepage extensions, the full-iteration
protocol comparison (`results/fulliter/`), the reports and slides in English and
Chinese, and the CI that recomputes every published number.
