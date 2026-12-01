#!/usr/bin/env python3
"""Does shrinking BASE_ITER from 10,000 to 40 change any test's latency?

The reduced suite (`course/OS_Eval_reduced.c`) runs every test with BASE_ITER 40
instead of the authors' 10,000, and drops the 60-second settle. `results/fulliter/`
holds three runs of the *unreduced* binary (`course/OS_Eval_fulliter.c`) on
4.4.0-210, so the reduction can be checked instead of argued.

This script compares the two on the same kernel:

  reduced  : results/kernel_summary.csv          (mean of three K-best runs)
  fulliter : results/fulliter/<kernel>/run*.csv  (mean of three K-best runs)

A test is called unchanged only when the two `mean ± stdev` intervals overlap —
the rule used everywhere else in this repository.

Usage:
    python3 analysis/fulliter_compare.py \
        --kernel 4.4.0-210-generic \
        --fulliter results/fulliter \
        --summary results/kernel_summary.csv

Outputs a markdown table (paste into docs/fulliter-note.md), a summary line, and
`analysis/fulliter_by_test.csv`.
"""

import argparse
import csv
import glob
import os
import statistics
import sys


def parse_kbest(path):
    values = {}
    with open(path) as fh:
        for line in fh:
            if "kbest:" not in line:
                continue
            name, _, value = line.partition(" kbest:,")
            try:
                values[name.strip()] = float(value.strip().rstrip(",")) * 1e9
            except ValueError:
                continue
    return values


def mean_sd(values):
    if len(values) < 2:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def load_reduced(summary_path, kernel):
    """kernel_summary.csv is already a mean/sd table in nanoseconds."""
    rows = {}
    with open(summary_path) as fh:
        for row in csv.DictReader(fh):
            if row["kernel"] != kernel:
                continue
            rows[row["test"]] = (float(row["mean_ns"]), float(row["stdev_ns"]))
    return rows


def load_fulliter(directory):
    runs = []
    for path in sorted(glob.glob(os.path.join(directory, "run*.csv"))):
        if os.path.basename(path).startswith("run") and "exit" not in path:
            runs.append(parse_kbest(path))
    if not runs:
        sys.exit("no run*.csv under %s" % directory)
    tests = sorted(set().union(*[set(r) for r in runs]))
    out = {}
    for test in tests:
        values = [r[test] for r in runs if test in r]
        if values:
            out[test] = mean_sd(values) + (len(values),)
    return out


def cv(mean, sd):
    return sd / mean if mean else float("nan")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kernel", default="4.4.0-210-generic")
    ap.add_argument("--fulliter", default="results/fulliter")
    ap.add_argument("--summary", default="results/kernel_summary.csv")
    ap.add_argument("--out", default="analysis/fulliter_by_test.csv")
    args = ap.parse_args()

    reduced = load_reduced(args.summary, args.kernel)
    full = load_fulliter(os.path.join(args.fulliter, args.kernel))
    if not reduced:
        sys.exit("kernel %r not found in %s" % (args.kernel, args.summary))

    shared = [t for t in sorted(set(reduced) & set(full)) if reduced[t][0] > 0]

    print("| Test | reduced, BASE_ITER 40 | fulliter, BASE_ITER 10000 | ratio | intervals |")
    print("| --- | --- | --- | --- | --- |")

    rows, overlap, differ = [], 0, 0
    for test in shared:
        rm, rs = reduced[test]
        fm, fs, _ = full[test]
        disjoint = (rm - rs) > (fm + fs) or (fm - fs) > (rm + rs)
        ratio = fm / rm
        rows.append((test, rm, rs, fm, fs, ratio, disjoint,
                     cv(rm, rs), cv(fm, fs)))
        overlap += 0 if disjoint else 1
        differ += 1 if disjoint else 0
        print("| %s | %.0f ± %.0f | %.0f ± %.0f | %.2f | %s |" %
              (test, rm, rs, fm, fs, ratio, "disjoint" if disjoint else "overlap"))

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["test", "reduced_mean_ns", "reduced_sd_ns",
                         "fulliter_mean_ns", "fulliter_sd_ns", "ratio",
                         "intervals", "reduced_cv", "fulliter_cv"])
        for r in rows:
            writer.writerow([r[0], "%.3f" % r[1], "%.3f" % r[2],
                             "%.3f" % r[3], "%.3f" % r[4], "%.4f" % r[5],
                             "disjoint" if r[6] else "overlap",
                             "%.4f" % r[7], "%.4f" % r[8]])

    ratios = [r[5] for r in rows]
    reduced_cvs = [r[7] for r in rows if r[7] == r[7]]
    full_cvs = [r[8] for r in rows if r[8] == r[8]]

    print()
    print("tests compared           : %d" % len(rows))
    print("intervals overlap        : %d (%.0f%%)" % (overlap, 100.0 * overlap / len(rows)))
    print("intervals disjoint       : %d" % differ)
    print("median ratio full/reduced: %.2f" % statistics.median(ratios))
    print("ratio range              : %.2f – %.2f" % (min(ratios), max(ratios)))
    print("median CV reduced        : %.1f%%" % (100 * statistics.median(reduced_cvs)))
    print("median CV fulliter       : %.1f%%" % (100 * statistics.median(full_cvs)))
    print("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
