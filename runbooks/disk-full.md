# Disk almost full

Fires when a watched volume is over 90% used. In the lab: `/data` on `web-01`.

## Confirm
1. Free space now and how fast it is filling. 91% for a month is not the same as 60% to 91% in an hour.
2. Is the space taken by files on the host, or is the volume itself the problem (latency, read only, errors)?
   Use the [fault domain tree](../docs/fault-domain-tree.md), node `disk`.

## Evidence
- Windows: `Get-PSDrive -PSProvider FileSystem`; the 15 biggest files with `Get-ChildItem <drive> -Recurse -File | Sort-Object Length -Descending | Select-Object -First 15 FullName,Length,LastWriteTime`; disk events 129 and 153 in the System log.
- Linux: `df -h` and `df -i`; `du -xh <mount> --max-depth=2 | sort -h | tail`; `find <mount> -xdev -size +100M -mtime -2 -ls`.

## Tier 2 may
- Remove only what the approved cleanup list allows (old logs already shipped, temp files, crash dumps), and write each path in the ticket.
- Never delete database files, backups or anything you cannot name.

## Escalate
After 20 minutes, or now if it is over 98%: server team (Tier 3). If the volume must grow or shows I/O errors: storage team.

## Close
Under 85% with the cause and what was removed written down.
