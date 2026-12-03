# Runbooks

One page per alert. Same order in every page: confirm it, collect evidence, what Tier 2 may fix, when to
escalate and to whom, how to close. The commands and escalation times also live in `triage/catalog.py`,
so the incident note and the shift handover always match these pages.

| Alert | Page | Escalate after |
|---|---|---|
| High CPU | [cpu-high.md](cpu-high.md) | 30 minutes |
| Low memory | [memory-low.md](memory-low.md) | 30 minutes |
| Disk almost full | [disk-full.md](disk-full.md) | 20 minutes |
| Service down | [service-down.md](service-down.md) | 15 minutes |
| Host unreachable | [host-unreachable.md](host-unreachable.md) | 10 minutes |
| Reboot pending after patching | [patch-reboot.md](patch-reboot.md) | 4 hours, or the end of the patch window |
| Errors in the event log | [event-log-errors.md](event-log-errors.md) | 60 minutes |
