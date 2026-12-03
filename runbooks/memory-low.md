# Low memory

Fires when available memory is under 10%.

## Confirm
1. Check the value now and on the graph. Memory that fills slowly over days is a leak, not a spike.
2. Check paging. Low memory plus heavy paging is what makes a server slow.

## Evidence
- Windows: `Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory,TotalVisibleMemorySize` and the top processes by `WorkingSet64`.
- Linux: `free -m`, `ps -eo pid,user,%mem,rss,cmd --sort=-%mem | head -10`, `vmstat 5 3`.

## Tier 2 may
- Record the top process and its growth. A restart of an application service only if its runbook allows it.

## Escalate
After 30 minutes: server team (Tier 3). If the VM shows ballooning on the hypervisor: virtualization team.

## Close
Available memory back over 15% for 15 minutes, cause in the ticket.
