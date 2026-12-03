```
Short description: High CPU on app-01: over 85% for 1 minute
Configuration item: app-01 (Application server for order processing, linux)
Source: zabbix alert ZBX-25237, open since 2026-12-03 13:40, last value 99.7%
Impact: 2 Medium. Urgency: 2 Medium. Priority: P3 Moderate.
Assignment group: Server monitoring, Tier 2

Steps to do and record here:
  [ ] Confirm the value is still high now, not a single spike (look at the last 15 minutes on the graph).
  [ ] Find the process or service using it.
  [ ] Check if a scheduled job, backup, antivirus scan or patch install is running.

Evidence to attach (linux):
  top -b -n 1 | head -20
  ps -eo pid,user,%cpu,cmd --sort=-%cpu | head -10

Where is the fault: start the tree at 'reach': Is the alert about disk space, disk latency or a read only file system?
Runbook: runbooks/cpu-high.md
Escalate to: Server team (Tier 3), if not fixed by 14:10 (30 minutes after it opened).
```

```
Short description: High CPU on web-01: over 85% for 1 minute
Configuration item: web-01 (Web server for the customer portal, linux)
Source: zabbix alert ZBX-25232, open since 2026-12-03 13:40, last value 97.5%
Impact: 1 High. Urgency: 2 Medium. Priority: P2 High.
Assignment group: Server monitoring, Tier 2

Steps to do and record here:
  [ ] Confirm the value is still high now, not a single spike (look at the last 15 minutes on the graph).
  [ ] Find the process or service using it.
  [ ] Check if a scheduled job, backup, antivirus scan or patch install is running.

Evidence to attach (linux):
  top -b -n 1 | head -20
  ps -eo pid,user,%cpu,cmd --sort=-%cpu | head -10

Where is the fault: start the tree at 'reach': Is the alert about disk space, disk latency or a read only file system?
Runbook: runbooks/cpu-high.md
Escalate to: Server team (Tier 3), if not fixed by 14:10 (30 minutes after it opened).
```

```
Short description: Host unreachable: app-01 sent no data for 1 minute
Configuration item: app-01 (Application server for order processing, linux)
Source: zabbix alert ZBX-25241, open since 2026-12-03 13:42, last value no data
Impact: 2 Medium. Urgency: 1 High. Priority: P2 High.
Assignment group: Server monitoring, Tier 2

Steps to do and record here:
  [ ] Test from the monitoring side: ping, then the agent port.
  [ ] Check the VM or server power state and console in the hypervisor or the hardware console.
  [ ] If it is up, test from the host itself: IP, gateway, DNS. Then trace the path to find where it stops.

Evidence to attach (linux):
  ping -c 4 <host>
  nc -zv -w 3 <host> 10050
  traceroute -T -p 10050 <host>
  dig +short <host>

Where is the fault: start the tree at 'start': Does the host answer from the monitoring side (ping and the agent port)?
Runbook: runbooks/host-unreachable.md
Escalate to: Network team, or the virtualization team if the VM is down, if not fixed by 13:52 (10 minutes after it opened).
```

```
Short description: Disk almost full on web-01: /data over 90%
Configuration item: web-01 (Web server for the customer portal, linux)
Source: zabbix alert ZBX-25234, open since 2026-12-03 13:38, last value 96.9%
Impact: 1 High. Urgency: 1 High. Priority: P1 Critical.
Assignment group: Server monitoring, Tier 2

Steps to do and record here:
  [ ] Confirm free space on the volume and how fast it is filling.
  [ ] Find the largest folders and recent large files (logs, dumps, temp, old backups).
  [ ] Do not delete anything that is not in the approved cleanup list. Record what was removed.

Evidence to attach (linux):
  df -h
  du -xh /data --max-depth=2 2>/dev/null | sort -h | tail -15
  find /data -xdev -size +100M -mtime -2 -ls

Where is the fault: start the tree at 'disk': Is the space taken by files on the host (logs, dumps, temp, old exports)?
Runbook: runbooks/disk-full.md
Escalate to: Server team (Tier 3), or the storage team if the volume itself must grow, if not fixed by 13:58 (20 minutes after it opened).
```

```
Short description: Service down on web-01: nginx is not running
Configuration item: web-01 (Web server for the customer portal, linux)
Source: zabbix alert ZBX-25235, open since 2026-12-03 13:38, last value 0
Impact: 1 High. Urgency: 1 High. Priority: P1 Critical.
Assignment group: Server monitoring, Tier 2

Steps to do and record here:
  [ ] Confirm the service is stopped and the port does not answer.
  [ ] Read the last lines of the service log and the system log around the time it stopped.
  [ ] If the runbook allows one restart, restart once and watch it for 5 minutes. A second failure is escalated, not restarted again.

Evidence to attach (linux):
  systemctl status <name> --no-pager
  journalctl -u <name> -n 50 --no-pager
  ss -ltnp | grep <port>

Where is the fault: start the tree at 'reach': Is the alert about disk space, disk latency or a read only file system?
Runbook: runbooks/service-down.md
Escalate to: Application owner, with the server team copied, if not fixed by 13:53 (15 minutes after it opened).
```

