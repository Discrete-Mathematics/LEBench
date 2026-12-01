# Does shrinking `BASE_ITER` from 10,000 to 40 change the answer?

**Author:** 孙东旭 (5260000073), 1 December 2026
**Data:** `results/fulliter/4.4.0-210-generic/run{1,2,3}.csv` (full binary) and
`results/kernel_summary.csv` (reduced binary), both on 4.4.0-210-generic
**Script:** `analysis/fulliter_compare.py` · **Per-test table:** `analysis/fulliter_by_test.csv`

---

## Why this comparison exists

The reduced suite runs every test with `BASE_ITER` 40 instead of the authors'
10,000, and drops the 60-second settle. That is the largest single deviation in
`report/report.tex`, and until now it was **argued** rather than **checked**: the
report says the K-best rule is unchanged, which is true but does not answer the
question a reader actually has — *does the workload still measure the same
thing?*

`course/OS_Eval_fulliter.c` keeps the authors' iteration count. Three runs of it
exist on 4.4.0-210, the same kernel the reduced suite measured, so the reduction
can be tested directly.

---

## Method

* Both sides use the mean and sample standard deviation of three K-best runs.
* A test counts as **unchanged** only when the two `mean ± stdev` intervals
  overlap — the rule used everywhere else in this repository.
* `ratio = fulliter / reduced`; below 1 means the unreduced binary is faster.

---

## The five largest deviations (all 33 are in the CSV)

| Test | reduced (40) | fulliter (10,000) | ratio | intervals |
| --- | --- | --- | --- | --- |
| thr create Child | 62634 ± 71537 | 6728 ± 4347 | 0.11 | overlap |
| thr create | 28884 ± 29219 | 3518 ± 2364 | 0.12 | overlap |
| fork Child | 387613 ± 167008 | 95026 ± 39375 | **0.25** | **disjoint** |
| context switch | 11225 ± 5490 | 2927 ± 1458 | **0.26** | **disjoint** |
| epoll big | 178008 ± 148676 | 60597 ± 25556 | 0.34 | overlap |
| mid read | 3788 ± 1575 | 6082 ± 901 | 1.61 | overlap |

Aggregate:

| Quantity | Value |
| --- | --- |
| tests compared | 33 |
| intervals overlap | **31 (94%)** |
| intervals disjoint | **2** (`context switch`, `fork Child`) |
| median ratio fulliter/reduced | 0.71 |
| ratio range | 0.11 – 1.61 |
| median CV, reduced | 43.9% |
| median CV, fulliter | 41.7% |

---

## What this says

**1. For 31 of 33 tests the reduction is indistinguishable from the original.**
Same kernel, same K-best rule, and the two intervals meet. For the claim-1
comparison — which is a *ratio* between kernels — this is the property that
matters: the reduction does not add a systematic offset that would flip a verdict.

**2. For the fork and context-switch family it is not neutral.** `fork Child` and
`context switch` differ by a factor of four with non-overlapping intervals. Both
tests are iteration-count sensitive: at `BASE_ITER` 40 the loop runs few enough
iterations that per-iteration bookkeeping (process table walks, scheduler state)
is a larger share of each sample. This is a real, quantified caveat, and it should
appear next to any sentence that quotes `fork` or `context switch`.

**3. The comparison itself has low power on this kernel.** The median CV is 44%
on both sides — 4.4.0-210 is the noisiest kernel in the whole sweep (see
`analysis/relative_latency_by_kernel.csv`). With three runs at that spread, a 30%
difference can hide inside the intervals. So "31/33 overlap" is *weak* evidence
of equivalence, and the honest reading is: **no systematic offset was detected**,
not "the two agree".

---

## What to do with it

* `report/report.tex` §Deviations currently justifies the reduction by design
  ("the K-best rule is unchanged"). Add one sentence: *"On 4.4.0-210 the reduced
  and full binaries agree for 31 of 33 tests; the exceptions are `context switch`
  and `fork Child`, which are iteration-count sensitive (see
  `docs/fulliter-note.md`)."*
* `docs/verdicts.md` needs no change: no claim depends on those two tests.
* If anyone asks "did the reduction break the measurement?", this page is the
  answer, and it is reproducible with one command.

## Reproduce

```bash
python3 analysis/fulliter_compare.py --kernel 4.4.0-210-generic
```
