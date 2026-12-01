#!/usr/bin/env python3
"""Do the two macrobenchmark hosts agree on the direction of the switch?

Claim 3 was run twice: `results/macro/` on the first host (i7-13700H guest) and
`results/macro-host2/` on a second machine (i9-14900HX). Each tree holds a
`summary.csv` with, per application and test, the mean ± stdev of three runs
under `default` and under `spectre_v2=off`.

The question this script answers is not "how fast" but "does the switch point
the same way on both hosts". For every application/test present on both hosts:

    ratio = mean(spectre-off) / mean(default)       (>1 faster)
    verdict on that host: faster / slower / unchanged
    unchanged = the two mean ± stdev intervals overlap

Usage:
    python3 analysis/crosshost_compare.py \
        --host1 results/macro --host2 results/macro-host2

Prints a direction matrix (paste into docs/crosshost-note.md) and writes
`analysis/crosshost_by_app.csv`.
"""

import argparse
import csv
import os
import sys


def load(path):
    """Return {(app, test): (default_mean, default_sd, off_mean, off_sd)}."""
    data = {}
    with open(path) as fh:
        for row in csv.DictReader(fh):
            if row.get("metric") != "throughput":
                continue
            key = (row["app"], row["test"])
            entry = data.setdefault(key, {})
            entry[row["config"]] = (float(row["mean"]), float(row["std"]))
    out = {}
    for key, entry in data.items():
        if "default" in entry and "spectre-off" in entry:
            out[key] = entry["default"] + entry["spectre-off"]
    return out


def classify(default_mean, default_sd, off_mean, off_sd):
    if (default_mean + default_sd) < (off_mean - off_sd):
        return "faster"
    if (off_mean + off_sd) < (default_mean - default_sd):
        return "slower"
    return "unchanged"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host1", default="results/macro")
    ap.add_argument("--host2", default="results/macro-host2")
    ap.add_argument("--out", default="analysis/crosshost_by_app.csv")
    args = ap.parse_args()

    one = load(os.path.join(args.host1, "summary.csv"))
    two = load(os.path.join(args.host2, "summary.csv"))
    shared = sorted(set(one) & set(two))
    if not shared:
        sys.exit("no application/test pair appears in both hosts")

    print("| Application | Test | host 1 ratio | host 1 | host 2 ratio | host 2 | agree? |")
    print("| --- | --- | --- | --- | --- | --- | --- |")

    rows, agree, comparable = [], 0, 0
    for key in shared:
        d1m, d1s, o1m, o1s = one[key]
        d2m, d2s, o2m, o2s = two[key]
        r1, r2 = o1m / d1m, o2m / d2m
        v1 = classify(d1m, d1s, o1m, o1s)
        v2 = classify(d2m, d2s, o2m, o2s)
        same = (v1 == v2)
        agree += 1 if same else 0
        comparable += 1 if v1 != "unchanged" and v2 != "unchanged" else 0
        rows.append((key[0], key[1], r1, v1, r2, v2, same))
        print("| %s | %s | %.3f | %s | %.3f | %s | %s |" %
              (key[0], key[1], r1, v1, r2, v2, "yes" if same else "**no**"))

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["app", "test", "host1_ratio", "host1_verdict",
                         "host2_ratio", "host2_verdict", "agree"])
        for r in rows:
            writer.writerow([r[0], r[1], "%.4f" % r[2], r[3], "%.4f" % r[4], r[5],
                             "yes" if r[6] else "no"])

    by_app = {}
    for r in rows:
        by_app.setdefault(r[0], []).append(r[6])

    print()
    print("pairs compared            : %d" % len(rows))
    print("same direction            : %d of %d" % (agree, len(rows)))
    print("both sides changed (power): %d" % comparable)
    for app, flags in sorted(by_app.items()):
        print("  %-8s %d/%d agree" % (app, sum(flags), len(flags)))
    print("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
