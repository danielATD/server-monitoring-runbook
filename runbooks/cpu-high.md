# High CPU

Fires when CPU stays over 85% for one minute (Zabbix trigger `min(system.cpu.util,1m)>85`).

## Confirm
1. Open the graph for the last 15 minutes. One spike that already ended is a note in the ticket, not an incident.
2. Check the host is not also unreachable. If it is, follow [host-unreachable.md](host-unreachable.md) first.

## Evidence
- Windows: `Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 5 -MaxSamples 3` and `Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name,Id,CPU`
- Linux: `top -b -n 1 | head -20` and `ps -eo pid,user,%cpu,cmd --sort=-%cpu | head -10`
- Is a backup, antivirus scan, patch install or scheduled job running now?

## Tier 2 may
- Wait for a known job that ends soon, and write down when it ends.
- Not kill processes on a production server without the owner or a runbook that names that process.

## Escalate
After 30 minutes, or right away if users report slowness: server team (Tier 3). If the process is normal and
the hypervisor shows contention, the virtualization team ([fault domain tree](../docs/fault-domain-tree.md), node `contention`).

## Close
CPU under the limit for 15 minutes, cause written in the ticket.
