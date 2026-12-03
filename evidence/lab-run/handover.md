# Shift handover: Lab run on GitHub Actions

Written 2026-12-03 13:42. Open alerts: 5.
By priority: P1 Critical 2, P2 High 2, P3 Moderate 1.

| Priority | Host | Alert | Open for | Last value | Next step | Escalation |
|---|---|---|---|---|---|---|
| P1 Critical | web-01 | Disk almost full | 4 min | 96.9% | Confirm free space on the volume and how fast it is filling. | escalate by 13:58: Server team (Tier 3), or the storage team if the volume itself must grow |
| P1 Critical | web-01 | Service down | 4 min | 0 | Confirm the service is stopped and the port does not answer. | escalate by 13:53: Application owner, with the server team copied |
| P2 High | web-01 | High CPU | 2 min | 97.5% | Confirm the value is still high now, not a single spike (look at the last 15 minutes on the graph). | escalate by 14:10: Server team (Tier 3) |
| P2 High | app-01 | Host unreachable | 0 min | no data | Test from the monitoring side: ping, then the agent port. | escalate by 13:52: Network team, or the virtualization team if the VM is down |
| P3 Moderate | app-01 | High CPU | 2 min | 99.7% | Confirm the value is still high now, not a single spike (look at the last 15 minutes on the graph). | escalate by 14:10: Server team (Tier 3) |

## Notes for the next shift

- app-01: host unreachable, high cpu. Other alerts on this host may be stale while it is unreachable. Fix reachability first.
- web-01: disk almost full, service down, high cpu. A full disk can stop a service. Free space first, then check the service.
