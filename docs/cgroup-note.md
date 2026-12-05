# Cgroup memory controller (Table 3, cause 6)

The paper reports that the memory controller makes `big munmap` about 81% slower
before Linux 3.17 and about 9% slower after, because uncharge was batched. On
4.4 the batching is already present, so the expected effect is small, and
turning the controller off should make munmap faster. `getpid` is the control.

## Design

One kernel, 4.4.0-210-generic, and the reduced suite (`course/OS_Eval_reduced.c`).
Three runs with the controller left on, then one `grub-reboot` into the same
kernel with `cgroup_disable=memory`, then three runs. The saved GRUB default
was not changed. After the off arm the guest was rebooted and came back as
`4.4.0-210-generic` without that parameter. `grub-install` was not used.

`results/toggles/cgroup-off/environment.txt` records the switch:
`cgroup_disable=memory` is on the command line, and `/proc/cgroups` shows the
memory controller with enabled=0. The on arm's line is enabled=1 and the
parameter is absent. Both arms ran as root. Each arm has three exit codes of 0
and 33 K-best rows.

## Result

Mean ± sample standard deviation of the three K-best values, in nanoseconds.
Ratio is off / on. Above 1 means the controller-off boot was slower.

| Test | controller on | `cgroup_disable=memory` | ratio | intervals |
|---|---|---|---|---|
| small munmap | 1833 ± 655 | 2073 ± 333 | 1.13 | overlap |
| mid munmap | 3670 ± 12 | 5490 ± 79 | 1.50 | disjoint |
| big munmap | 132788 ± 65532 | 211985 ± 27688 | 1.60 | overlap |
| getpid (control) | 169 ± 67 | 256 ± 39 | 1.52 | overlap |

`mid munmap` is the row that actually separates, and it moves the wrong way:
turning the controller off made it slower, not faster. Ten other tests also
separate (fork, select, mmap, read, write, and the big page fault). Every one
of those is slower on the off boot as well.

## Verdict

**Not supported.** The paper's munmap speedup does not appear. The separated
rows are slower across the suite, not a munmap-only change.

Logs: `results/toggles/cgroup-on/`, `results/toggles/cgroup-off/`.
