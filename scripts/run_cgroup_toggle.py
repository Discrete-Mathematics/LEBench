#!/usr/bin/env python3
"""Measure cgroup memory on and off on the installed 4.4.0-210 guest.

The default boot is three reduced-suite runs with the memory controller left
on. A one-shot grub-reboot then boots the same kernel with
cgroup_disable=memory for three more runs. GRUB's saved default is not
changed, and this script never calls grub-install. A final reboot returns
the guest to the default command line.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vm_kernel_sweep as sweep

ROOT = sweep.ROOT
GUEST = "/home/lebench/LEBench"
RELEASE = "4.4.0-210-generic"
SECRET = None


def show(text):
    text = text or ""
    if SECRET:
        text = text.replace(SECRET, "***")
    sys.stdout.write(text[-2000:])
    if text and not text.endswith("\n"):
        sys.stdout.write("\n")
    sys.stdout.flush()


def scp_to(local, remote):
    completed = subprocess.run(
        [
            "scp", "-P", "2222",
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "PreferredAuthentications=password",
            "-o", "PubkeyAuthentication=no",
            str(local),
            "lebench@127.0.0.1:%s" % remote,
        ],
        env=_askpass(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
    )
    if completed.returncode != 0:
        show(completed.stderr.decode("utf-8", "replace"))
        raise SystemExit("scp failed: %s" % local)


def _askpass():
    env = os.environ.copy()
    env["SSH_ASKPASS"] = r"D:\VMs\LEBench\askpass.cmd"
    env["SSH_ASKPASS_REQUIRE"] = "force"
    env["DISPLAY"] = "none"
    return env


def scp_from(remote, local):
    local.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [
            "scp", "-P", "2222", "-r",
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "PreferredAuthentications=password",
            "-o", "PubkeyAuthentication=no",
            "lebench@127.0.0.1:%s" % remote,
            str(local),
        ],
        env=_askpass(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=180,
    )
    if completed.returncode != 0:
        show(completed.stderr.decode("utf-8", "replace"))
        raise SystemExit("scp from guest failed")


def wait_up(timeout_s):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        current = sweep.uname()
        if current:
            return current
        time.sleep(5)
    return None


def run_arm(label):
    script = "\n".join([
        "set -e",
        "cd %s" % GUEST,
        "sed -i 's/\\r$//' course/course/run_toggle.py course/OS_Eval_reduced.c",
        "gcc -O0 -pthread -o course/sweep_bench course/OS_Eval_reduced.c",
        "python3 course/course/run_toggle.py --label %s --runs 3" % label,
        "chown -R lebench:lebench results/toggles",
        "echo ARM_OK %s" % label,
    ]) + "\n"
    code, out, err = sweep.sudo_script(SECRET, script, 900)
    show(out)
    show(err)
    if code != 0 or "ARM_OK %s" % label not in out:
        raise SystemExit("arm %s failed (exit %s)" % (label, code))


def boot_cgroup_off():
    script = "\n".join([
        "set -e",
        "REL=$(uname -r)",
        'test "$REL" = "%s"' % RELEASE,
        "UUID=$(sed -n 's/.*root=UUID=\\([^ ]*\\).*/\\1/p' /proc/cmdline)",
        'test -n "$UUID"',
        "CUSTOM=/etc/grub.d/40_custom",
        'if [ ! -f "$CUSTOM" ]; then',
        "  printf '%s\\n' '#!/bin/sh' 'exec tail -n +3 $0' > \"$CUSTOM\"",
        "fi",
        "if ! grep -q \"menuentry 'LEBench cgroupmemoff'\" \"$CUSTOM\"; then",
        "  cat >> \"$CUSTOM\" <<EOF",
        "menuentry 'LEBench cgroupmemoff' {",
        "    recordfail",
        "    load_video",
        "    insmod gzio",
        "    insmod part_msdos",
        "    insmod ext2",
        "    set root='hd0,msdos1'",
        "    search --no-floppy --fs-uuid --set=root $UUID",
        "    linux /boot/vmlinuz-$REL root=UUID=$UUID ro quiet cgroup_disable=memory",
        "    initrd /boot/initrd.img-$REL",
        "}",
        "EOF",
        "fi",
        'chmod 755 "$CUSTOM"',
        "update-grub",
        "grub-reboot 'LEBench cgroupmemoff'",
        "echo GRUB_OK",
        "reboot",
    ]) + "\n"
    code, out, err = sweep.sudo_script(SECRET, script, 120)
    show(out)
    show(err)
    return code, out


def cmdline():
    code, out, err = sweep.ssh("cat /proc/cmdline; echo; uname -r", 30)
    show(out)
    show(err)
    return code, out


def main():
    global SECRET
    SECRET = sweep.password() if hasattr(sweep, "password") else None
    if SECRET is None:
        # vm_kernel_sweep reads the password inside sudo_script's callers.
        # Reuse the same file the other runners use, and never print it.
        import re
        value = os.environ.get("LEBENCH_VM_PASSWORD")
        if not value:
            text = Path(r"D:\VMs\LEBench\LOGIN.txt").read_text(encoding="utf-8")
            match = re.search(r"Password:\s*(\S+)", text)
            if not match:
                raise SystemExit("password not found")
            value = match.group(1)
        SECRET = value

    print("waiting for ssh", flush=True)
    current = wait_up(240)
    print("booted", current, flush=True)
    if current != RELEASE:
        raise SystemExit("refusing to toggle a kernel other than %s" % RELEASE)

    sweep.ssh("mkdir -p %s/course/course %s/results/toggles" % (GUEST, GUEST), 30)
    scp_to(ROOT / "course" / "course" / "run_toggle.py", GUEST + "/course/course/run_toggle.py")
    scp_to(ROOT / "course" / "OS_Eval_reduced.c", GUEST + "/course/OS_Eval_reduced.c")

    print("arm cgroup-on", flush=True)
    run_arm("cgroup-on")
    code, text = cmdline()
    if "cgroup_disable=memory" in text:
        raise SystemExit("default boot already disables the memory controller")

    print("grub-reboot cgroup_disable=memory", flush=True)
    boot_cgroup_off()
    off_booted = False
    try:
        deadline = time.time() + 50
        while time.time() < deadline and sweep.uname() is not None:
            time.sleep(2)
        current = sweep.wait_kernel(RELEASE, 240)
        print("back", current, flush=True)
        code, text = cmdline()
        if current != RELEASE or "cgroup_disable=memory" not in text:
            raise SystemExit("cgroup_disable=memory did not boot")
        off_booted = True
        print("arm cgroup-off", flush=True)
        run_arm("cgroup-off")
    finally:
        if off_booted or sweep.uname() is None:
            print("reboot to saved default", flush=True)
            sweep.sudo_script(SECRET, "reboot\n", 30)
            deadline = time.time() + 50
            while time.time() < deadline and sweep.uname() is not None:
                time.sleep(2)
            returned = wait_up(240)
            print("default", returned, flush=True)

    print("pull results", flush=True)
    scp_from(GUEST + "/results/toggles/cgroup-on", ROOT / "results" / "toggles")
    scp_from(GUEST + "/results/toggles/cgroup-off", ROOT / "results" / "toggles")
    print("done", flush=True)


if __name__ == "__main__":
    main()
