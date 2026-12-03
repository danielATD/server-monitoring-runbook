"""What to do for each kind of alert: runbook, first checks, evidence, when to escalate and to whom."""

CHECKS = {
    "cpu": dict(
        runbook="runbooks/cpu-high.md",
        title="High CPU",
        first_checks=[
            "Confirm the value is still high now, not a single spike (look at the last 15 minutes on the graph).",
            "Find the process or service using it.",
            "Check if a scheduled job, backup, antivirus scan or patch install is running.",
        ],
        evidence={
            "windows": ["Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 5 -MaxSamples 3",
                        "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name,Id,CPU"],
            "linux": ["top -b -n 1 | head -20", "ps -eo pid,user,%cpu,cmd --sort=-%cpu | head -10"],
        },
        escalate_after_min=30, escalate_to="Server team (Tier 3)", tree_start="reach",
    ),
    "memory": dict(
        runbook="runbooks/memory-low.md",
        title="Low memory",
        first_checks=[
            "Confirm available memory is still under the threshold.",
            "Find the process holding the most memory and whether it keeps growing.",
            "Check paging: high paging with low memory slows everything on the host.",
        ],
        evidence={
            "windows": ["Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory,TotalVisibleMemorySize",
                        "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name,Id,WorkingSet64"],
            "linux": ["free -m", "ps -eo pid,user,%mem,rss,cmd --sort=-%mem | head -10", "vmstat 5 3"],
        },
        escalate_after_min=30, escalate_to="Server team (Tier 3)", tree_start="reach",
    ),
    "disk": dict(
        runbook="runbooks/disk-full.md",
        title="Disk almost full",
        first_checks=[
            "Confirm free space on the volume and how fast it is filling.",
            "Find the largest folders and recent large files (logs, dumps, temp, old backups).",
            "Do not delete anything that is not in the approved cleanup list. Record what was removed.",
        ],
        evidence={
            "windows": ["Get-PSDrive -PSProvider FileSystem",
                        "Get-ChildItem D:\\ -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 15 FullName,Length,LastWriteTime"],
            "linux": ["df -h", "du -xh /data --max-depth=2 2>/dev/null | sort -h | tail -15", "find /data -xdev -size +100M -mtime -2 -ls"],
        },
        escalate_after_min=20, escalate_to="Server team (Tier 3), or the storage team if the volume itself must grow",
        tree_start="disk",
    ),
    "service": dict(
        runbook="runbooks/service-down.md",
        title="Service down",
        first_checks=[
            "Confirm the service is stopped and the port does not answer.",
            "Read the last lines of the service log and the system log around the time it stopped.",
            "If the runbook allows one restart, restart once and watch it for 5 minutes. A second failure is escalated, not restarted again.",
        ],
        evidence={
            "windows": ["Get-Service -Name <name> | Select-Object Name,Status,StartType",
                        "Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Service Control Manager'; StartTime=(Get-Date).AddHours(-2)}",
                        "Test-NetConnection <host> -Port <port>"],
            "linux": ["systemctl status <name> --no-pager", "journalctl -u <name> -n 50 --no-pager", "ss -ltnp | grep <port>"],
        },
        escalate_after_min=15, escalate_to="Application owner, with the server team copied",
        tree_start="reach",
    ),
    "unreachable": dict(
        runbook="runbooks/host-unreachable.md",
        title="Host unreachable",
        first_checks=[
            "Test from the monitoring side: ping, then the agent port.",
            "Check the VM or server power state and console in the hypervisor or the hardware console.",
            "If it is up, test from the host itself: IP, gateway, DNS. Then trace the path to find where it stops.",
        ],
        evidence={
            "windows": ["Test-NetConnection <host> -Port 10050 -InformationLevel Detailed", "tracert <host>", "Resolve-DnsName <host>"],
            "linux": ["ping -c 4 <host>", "nc -zv -w 3 <host> 10050", "traceroute -T -p 10050 <host>", "dig +short <host>"],
        },
        escalate_after_min=10, escalate_to="Network team, or the virtualization team if the VM is down",
        tree_start="start",
    ),
    "reboot_pending": dict(
        runbook="runbooks/patch-reboot.md",
        title="Reboot pending after patching",
        first_checks=[
            "Confirm the patch window and the change number that allows the reboot.",
            "Check which updates were installed and which key says a reboot is pending.",
            "After the reboot: last boot time, automatic services running, no new errors in the System log.",
        ],
        evidence={
            "windows": ["Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5",
                        "(Get-CimInstance Win32_OperatingSystem).LastBootUpTime",
                        "Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Component Based Servicing\\RebootPending'"],
            "linux": ["ls /var/run/reboot-required 2>/dev/null && cat /var/run/reboot-required.pkgs", "uptime -s"],
        },
        escalate_after_min=240, escalate_to="Change owner of the patch window", tree_start="reach",
    ),
    "event_errors": dict(
        runbook="runbooks/event-log-errors.md",
        title="Errors in the event log",
        first_checks=[
            "Group the errors by source and event ID. One error repeated 200 times is one problem.",
            "Match the time of the first error with other alerts on the same host.",
            "Search the knowledge base for the source and event ID before escalating.",
        ],
        evidence={
            "windows": ["Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddHours(-24)} | Group-Object ProviderName,Id | Sort-Object Count -Descending"],
            "linux": ["journalctl -p err -S -24h --no-pager | tail -50"],
        },
        escalate_after_min=60, escalate_to="Server team (Tier 3)", tree_start="reach",
    ),
}


def get(check):
    if check not in CHECKS:
        raise KeyError(f"no runbook for check '{check}'")
    return CHECKS[check]
