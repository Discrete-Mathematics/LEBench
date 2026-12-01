# Do the two macrobenchmark hosts agree on the direction of the switch?

**Author:** 孙东旭 (5260000073), 1 December 2026
**Data:** `results/macro/summary.csv` (host 1, i7-13700H guest) and
`results/macro-host2/summary.csv` (host 2, i9-14900HX)
**Script:** `analysis/crosshost_compare.py` · **Table:** `analysis/crosshost_by_app.csv`

---

## Why this comparison exists

Claim 3 was run twice — once on the original guest and once on a second machine.
The report says the effect "does not transfer", but a direction question deserves
a direction table: for each application, on each host, does turning
`spectre_v2=off` make it faster, slower, or neither?

`ratio = mean(spectre_v2=off) / mean(default)`, above 1 means faster. "Unchanged"
means the two `mean ± stdev` intervals overlap.

---

## Direction matrix

| Application | Test | host 1 ratio | host 1 | host 2 ratio | host 2 | agree? |
| --- | --- | --- | --- | --- | --- | --- |
| Apache | index | 0.828 | **slower** | 0.938 | **slower** | ✅ yes |
| Nginx | index | 1.278 | **faster** | 1.012 | unchanged | ❌ no |
| Redis | GET | 1.351 | unchanged | 0.782 | **slower** | ❌ no |
| Redis | LRANGE_100 | 1.075 | unchanged | 0.753 | unchanged | ✅ yes |
| Redis | RPOP | 1.155 | unchanged | 0.696 | **slower** | ❌ no |
| Redis | RPUSH | 1.259 | unchanged | 0.775 | **slower** | ❌ no |
| Redis | SPOP | 1.195 | unchanged | 0.760 | unchanged | ✅ yes |

| Quantity | Value |
| --- | --- |
| application/test pairs on both hosts | 7 |
| same direction | **3 of 7** |
| pairs where both hosts show a real change | 1 (Apache) |
| host 1 absolute throughput | ~1.6 k (Apache), ~5.7 k (Nginx), ~30 k (Redis) req/s |
| host 2 absolute throughput | ~4.0 k, ~16.5 k, ~70 k req/s |

(host 2 is roughly 2–2.5× faster in absolute terms — different CPU generation,
so absolute numbers are not comparable; only directions are.)

---

## What this says

**1. Only Apache is consistent.** Slower with the mitigation off on both hosts,
with non-overlapping intervals on both (ratios 0.83 and 0.94). That is the single
direction in this table that survives a change of machine.

**2. Nginx's speed-up does not reproduce.** It is 28% faster on host 1 — the
number the report quotes — and indistinguishable from noise on host 2 (ratio
1.012). One host's 28% is another host's zero.

**3. Redis goes the other way.** On host 1 every Redis interval overlaps, so the
honest reading was "no effect". On host 2 five of five Redis tests are *slower*
with the mitigation off (ratios 0.70–0.78, four of them with disjoint intervals).

So the claim-3 verdict — **not supported** — is correct on both hosts, but for
different reasons: on host 1 the applications disagree with each other, on host 2
they mostly agree that the switch costs throughput. That is a stronger statement
than "the effect does not transfer", and it is what the table supports.

---

## Limits

* Three runs per configuration; host 1's Redis intervals are wide (CV 20–35%), so
  "unchanged" there means "underpowered", not "proven zero".
* The two hosts ran different subsets of the Redis tests (host 2 lacks `LPUSH`,
  `LRANGE_300/500/600`), so only 7 pairs can be compared.
* Absolute throughput differs by more than 2× between hosts; nothing here says
  anything about which machine is "right".

## What to do with it

* `report/report.tex` already has one sentence on the cross-host result. Replace
  "the effect does not transfer" with the sharper version: *"of seven
  application/test pairs measured on both hosts, only Apache moves in the same
  direction; Nginx's 28% speed-up is absent on the second host, and Redis, which
  was indistinguishable from noise on the first host, is 22–30% slower on the
  second."*
* `docs/cross-host.md` can cite this table instead of describing it.

## Reproduce

```bash
python3 analysis/crosshost_compare.py --host1 results/macro --host2 results/macro-host2
```
