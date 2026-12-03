# Fault domain tree

Is it the operating system, the virtualization, the storage, the backup, the network or the firewall?
Generated from `triage/tree.py` with `python -m triage tree`. Start at `start` for an unreachable host,
at `reach` for anything else.

## `start`: Does the host answer from the monitoring side (ping and the agent port)?

Windows:

    ping -n 4 <host>
    Test-NetConnection <host> -Port 10050

Linux or hypervisor:

    ping -c 4 <host>
    nc -zv -w 3 <host> 10050

- Yes: go to `reach`
- No: go to `console`

## `console`: Is the VM or server powered on, with a console that responds?

Windows:

    Get-VM -Name <vm> | Select-Object Name,State,Uptime   (Hyper-V)

Linux or hypervisor:

    vim-cmd vmsvc/getallvms ; vim-cmd vmsvc/power.getstate <vmid>   (ESXi shell)
    Hardware console (iLO, iDRAC or OneView): power and health

- Yes: go to `local_net`
- No: **virtualization**: Virtualization or hardware: VM powered off, host down, resource contention. Virtualization team.

## `local_net`: From its own console, does the host have its IP, reach its gateway and resolve names?

Windows:

    ipconfig /all
    Test-NetConnection <gateway>
    Resolve-DnsName <monitoring-server>

Linux or hypervisor:

    ip -br addr ; ip route
    ping -c 3 <gateway>
    nslookup <monitoring-server>

- Yes: go to `path`
- No: **network**: Network: NIC, VLAN or port group, DHCP, DNS or routing. Network team.

## `path`: Does the trace stop at a firewall, or does ping work while the port is refused or filtered?

Windows:

    tracert <host>
    Test-NetConnection <host> -Port 10050 -InformationLevel Detailed

Linux or hypervisor:

    traceroute <host>
    traceroute -T -p 10050 <host>

- Yes: **firewall**: Firewall: the path is blocked between the zones. Network security team.
- No: **os**: Operating system: a process, a service, the host firewall or the agent. Server team.

## `reach`: Is the alert about disk space, disk latency or a read only file system?

Windows:

    Get-PSDrive -PSProvider FileSystem
    Get-Counter '\PhysicalDisk(*)\Avg. Disk sec/Transfer'

Linux or hypervisor:

    df -h ; df -i
    iostat -x 5 3
    mount | grep ' ro,'

- Yes: go to `disk`
- No: go to `backup`

## `disk`: Is the space taken by files on the host (logs, dumps, temp, old exports)?

Windows:

    Get-ChildItem <drive> -Recurse -File | Sort-Object Length -Descending | Select-Object -First 15
    Get-WinEvent -FilterHashtable @{LogName='System'; Id=129,153} -MaxEvents 20

Linux or hypervisor:

    du -xh <mount> --max-depth=2 | sort -h | tail
    dmesg -T | grep -iE 'i/o error|timeout' | tail

- Yes: **os**: Operating system: a process, a service, the host firewall or the agent. Server team.
- No: **storage**: Storage: datastore, LUN, path or latency, not files on the host. Storage team.

## `backup`: Did it start inside a backup or snapshot window, or does the backup job log the same error?

Windows:

    vssadmin list writers
    Get-WinEvent -LogName Application -MaxEvents 50 | Where-Object ProviderName -like '*VSS*'

Linux or hypervisor:

    journalctl -S -3h --no-pager | grep -iE 'backup|snapshot'
    Backup console: last job result for <host>

- Yes: **backup**: Backup: a backup job, snapshot or VSS writer caused it. Backup team.
- No: go to `process`

## `process`: Is it explained by a process or service on the host?

Windows:

    Get-Process | Sort-Object CPU -Descending | Select-Object -First 10
    Get-CimInstance Win32_Service -Filter "StartMode='Auto' AND State<>'Running'"

Linux or hypervisor:

    top -b -n 1 | head -20
    systemctl --failed --no-pager

- Yes: **os**: Operating system: a process, a service, the host firewall or the agent. Server team.
- No: go to `contention`

## `contention`: Does the hypervisor show contention for this VM (CPU ready, ballooning, a host alarm)?

Windows:

    Hyper-V: Get-VMHost ; Measure-VM -Name <vm>

Linux or hypervisor:

    esxtop (CPU %RDY, MEM MCTLSZ)
    vSphere performance chart and alarms for <vm>

- Yes: **virtualization**: Virtualization or hardware: VM powered off, host down, resource contention. Virtualization team.
- No: **os**: Operating system: a process, a service, the host firewall or the agent. Server team.

## Layers

- **os**: Operating system: a process, a service, the host firewall or the agent. Server team.
- **virtualization**: Virtualization or hardware: VM powered off, host down, resource contention. Virtualization team.
- **storage**: Storage: datastore, LUN, path or latency, not files on the host. Storage team.
- **backup**: Backup: a backup job, snapshot or VSS writer caused it. Backup team.
- **network**: Network: NIC, VLAN or port group, DHCP, DNS or routing. Network team.
- **firewall**: Firewall: the path is blocked between the zones. Network security team.
