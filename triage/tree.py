"""Where is the fault? Operating system, virtualization, storage, backup, network or firewall.

Each node is a yes or no question with the commands that answer it. Leaves name the layer and the team.
"""

LAYERS = {
    "os": "Operating system: a process, a service, the host firewall or the agent. Server team.",
    "virtualization": "Virtualization or hardware: VM powered off, host down, resource contention. Virtualization team.",
    "storage": "Storage: datastore, LUN, path or latency, not files on the host. Storage team.",
    "backup": "Backup: a backup job, snapshot or VSS writer caused it. Backup team.",
    "network": "Network: NIC, VLAN or port group, DHCP, DNS or routing. Network team.",
    "firewall": "Firewall: the path is blocked between the zones. Network security team.",
}

NODES = {
    "start": dict(
        q="Does the host answer from the monitoring side (ping and the agent port)?",
        windows=["ping -n 4 <host>", "Test-NetConnection <host> -Port 10050"],
        linux=["ping -c 4 <host>", "nc -zv -w 3 <host> 10050"],
        yes="reach", no="console"),
    "console": dict(
        q="Is the VM or server powered on, with a console that responds?",
        windows=["Get-VM -Name <vm> | Select-Object Name,State,Uptime   (Hyper-V)"],
        linux=["vim-cmd vmsvc/getallvms ; vim-cmd vmsvc/power.getstate <vmid>   (ESXi shell)",
               "Hardware console (iLO, iDRAC or OneView): power and health"],
        yes="local_net", no="@virtualization"),
    "local_net": dict(
        q="From its own console, does the host have its IP, reach its gateway and resolve names?",
        windows=["ipconfig /all", "Test-NetConnection <gateway>", "Resolve-DnsName <monitoring-server>"],
        linux=["ip -br addr ; ip route", "ping -c 3 <gateway>", "nslookup <monitoring-server>"],
        yes="path", no="@network"),
    "path": dict(
        q="Does the trace stop at a firewall, or does ping work while the port is refused or filtered?",
        windows=["tracert <host>", "Test-NetConnection <host> -Port 10050 -InformationLevel Detailed"],
        linux=["traceroute <host>", "traceroute -T -p 10050 <host>"],
        yes="@firewall", no="@os"),
    "reach": dict(
        q="Is the alert about disk space, disk latency or a read only file system?",
        windows=["Get-PSDrive -PSProvider FileSystem", "Get-Counter '\\PhysicalDisk(*)\\Avg. Disk sec/Transfer'"],
        linux=["df -h ; df -i", "iostat -x 5 3", "mount | grep ' ro,'"],
        yes="disk", no="backup"),
    "disk": dict(
        q="Is the space taken by files on the host (logs, dumps, temp, old exports)?",
        windows=["Get-ChildItem <drive> -Recurse -File | Sort-Object Length -Descending | Select-Object -First 15",
                 "Get-WinEvent -FilterHashtable @{LogName='System'; Id=129,153} -MaxEvents 20"],
        linux=["du -xh <mount> --max-depth=2 | sort -h | tail", "dmesg -T | grep -iE 'i/o error|timeout' | tail"],
        yes="@os", no="@storage"),
    "backup": dict(
        q="Did it start inside a backup or snapshot window, or does the backup job log the same error?",
        windows=["vssadmin list writers", "Get-WinEvent -LogName Application -MaxEvents 50 | Where-Object ProviderName -like '*VSS*'"],
        linux=["journalctl -S -3h --no-pager | grep -iE 'backup|snapshot'", "Backup console: last job result for <host>"],
        yes="@backup", no="process"),
    "process": dict(
        q="Is it explained by a process or service on the host?",
        windows=["Get-Process | Sort-Object CPU -Descending | Select-Object -First 10",
                 "Get-CimInstance Win32_Service -Filter \"StartMode='Auto' AND State<>'Running'\""],
        linux=["top -b -n 1 | head -20", "systemctl --failed --no-pager"],
        yes="@os", no="contention"),
    "contention": dict(
        q="Does the hypervisor show contention for this VM (CPU ready, ballooning, a host alarm)?",
        windows=["Hyper-V: Get-VMHost ; Measure-VM -Name <vm>"],
        linux=["esxtop (CPU %RDY, MEM MCTLSZ)", "vSphere performance chart and alarms for <vm>"],
        yes="@virtualization", no="@os"),
}


def locate(answers, start="start"):
    """Walk the tree with answers {node: True or False}. Returns (path, layer)."""
    node, path = start, []
    while not node.startswith("@"):
        if node not in answers:
            raise ValueError(f"need an answer for '{node}': {NODES[node]['q']}")
        path.append((node, answers[node]))
        node = NODES[node]["yes" if answers[node] else "no"]
    return path, node[1:]


def markdown():
    out = ["# Fault domain tree", "",
           "Is it the operating system, the virtualization, the storage, the backup, the network or the firewall?",
           "Generated from `triage/tree.py` with `python -m triage tree`. Start at `start` for an unreachable host,",
           "at `reach` for anything else.", ""]
    for name, n in NODES.items():
        out += [f"## `{name}`: {n['q']}", ""]
        out += ["Windows:", ""] + [f"    {c}" for c in n["windows"]] + [""]
        out += ["Linux or hypervisor:", ""] + [f"    {c}" for c in n["linux"]] + [""]
        for word in ("yes", "no"):
            nxt = n[word]
            dest = f"**{nxt[1:]}**: {LAYERS[nxt[1:]]}" if nxt.startswith("@") else f"go to `{nxt}`"
            out.append(f"- {word.capitalize()}: {dest}")
        out.append("")
    out += ["## Layers", ""] + [f"- **{k}**: {v}" for k, v in LAYERS.items()]
    return "\n".join(out) + "\n"
