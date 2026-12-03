"""Linux health check, the same checks and output shape as windows/ServerHealth.psm1.

  python -m health.linux            table
  python -m health.linux --json     JSON for the ticket
Exit code: 0 all OK, 1 at least one WARN, 2 at least one CRIT.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta

LIMITS = {"cpu": (80, 95), "memory_used": (85, 95), "disk_used": (85, 95)}
SKIP_FS = {"proc", "sysfs", "devtmpfs", "devpts", "tmpfs", "cgroup", "cgroup2", "overlay", "squashfs", "securityfs",
           "pstore", "debugfs", "tracefs", "mqueue", "hugetlbfs", "fusectl", "configfs", "bpf", "autofs", "binfmt_misc",
           "nsfs", "ramfs", "efivarfs", "fuse.portal", "fuse.gvfsd-fuse", "rpc_pipefs"}


def status(value, warn, crit):
    if value >= crit:
        return "CRIT"
    if value >= warn:
        return "WARN"
    return "OK"


def result(check, st, value, detail):
    return {"check": check, "status": st, "value": value, "detail": detail}


def cpu_percent(stat_a, stat_b):
    """CPU busy percent between two /proc/stat 'cpu' lines."""
    a = [int(x) for x in stat_a.split()[1:]]
    b = [int(x) for x in stat_b.split()[1:]]
    idle = (b[3] + b[4]) - (a[3] + a[4])
    total = sum(b) - sum(a)
    return round(100 * (total - idle) / total, 1) if total else 0.0


def memory_used_percent(meminfo):
    vals = {}
    for line in meminfo.splitlines():
        k, _, v = line.partition(":")
        vals[k] = int(v.split()[0]) if v.strip() else 0
    return round(100 * (1 - vals["MemAvailable"] / vals["MemTotal"]), 1)


def real_mounts(mounts_text):
    seen, out = set(), []
    for line in mounts_text.splitlines():
        parts = line.split()
        if len(parts) < 3 or parts[2] in SKIP_FS or parts[0] in seen or parts[1].startswith("/snap"):
            continue
        seen.add(parts[0])
        out.append(parts[1])
    return out


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def run(cmd):
    if not shutil.which(cmd[0]):
        return None
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return p.stdout


def check_cpu():
    a = read("/proc/stat").splitlines()[0]
    time.sleep(1)
    b = read("/proc/stat").splitlines()[0]
    v = cpu_percent(a, b)
    return result("CPU", status(v, *LIMITS["cpu"]), f"{v}%", "busy over 1 second")


def check_memory():
    v = memory_used_percent(read("/proc/meminfo"))
    return result("Memory", status(v, *LIMITS["memory_used"]), f"{v}%", "used, from MemAvailable")


def check_disks():
    out = []
    for m in real_mounts(read("/proc/mounts")):
        try:
            u = shutil.disk_usage(m)
        except OSError:
            continue
        v = round(100 * u.used / u.total, 1) if u.total else 0.0
        out.append(result(f"Disk {m}", status(v, *LIMITS["disk_used"]), f"{v}%", f"{u.free // 2**30} GB free"))
    return out


def check_failed_units(text=None):
    text = run(["systemctl", "--failed", "--no-legend", "--plain"]) if text is None else text
    if text is None:
        return result("Failed services", "OK", "n/a", "systemctl not available")
    units = [ln.split()[0] for ln in text.splitlines() if ln.strip()]
    return result("Failed services", "CRIT" if units else "OK", str(len(units)), ", ".join(units) or "none")


def check_errors(text=None):
    text = run(["journalctl", "-p", "err", "-S", "-24h", "-q", "--no-pager", "-o", "cat"]) if text is None else text
    if text is None:
        return result("Log errors 24h", "OK", "n/a", "journalctl not available")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    st = "WARN" if len(lines) >= 20 else "OK"
    return result("Log errors 24h", st, str(len(lines)), lines[-1][:120] if lines else "none")


def check_reboot(flag="/var/run/reboot-required", uptime_text=None, now=None):
    up = float((uptime_text or read("/proc/uptime")).split()[0])
    now = now or datetime.now()
    boot = now - timedelta(seconds=up)
    pending = os.path.exists(flag)
    detail = f"last boot {boot:%Y-%m-%d %H:%M}"
    return result("Reboot pending", "WARN" if pending else "OK", "yes" if pending else "no", detail)


def collect():
    return [check_cpu(), check_memory(), *check_disks(), check_failed_units(), check_errors(), check_reboot()]


def exit_code(results):
    states = {r["status"] for r in results}
    return 2 if "CRIT" in states else 1 if "WARN" in states else 0


def table(results):
    w = max(len(r["check"]) for r in results)
    return "\n".join(f"{r['check']:<{w}}  {r['status']:<4}  {r['value']:>7}  {r['detail']}" for r in results)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    res = collect()
    if "--json" in argv:
        print(json.dumps({"host": os.uname().nodename, "checked": datetime.now().astimezone().isoformat(timespec="seconds"),
                          "results": res}, indent=2))
    else:
        print(table(res))
    return exit_code(res)


if __name__ == "__main__":
    raise SystemExit(main())
