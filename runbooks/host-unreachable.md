# Host unreachable

Fires when the agent sends no data for one minute. Any other alert on the same host may be stale until this is fixed.

## Confirm and locate
Walk the [fault domain tree](../docs/fault-domain-tree.md) from `start`:
1. From the monitoring side: `ping`, then the agent port (`Test-NetConnection <host> -Port 10050`, `nc -zv <host> 10050`).
2. If it does not answer: power state and console in the hypervisor or the hardware console.
3. If it is up: from its own console, IP, gateway and DNS (`ipconfig /all`, `ip route`, `nslookup`).
4. If the host looks fine: trace the path (`tracert`, `traceroute -T -p 10050`) to see where it stops.

## Evidence
Paste the output of each command with the time you ran it. The last hop that answered goes in the short description.

## Tier 2 may
- Nothing on the network or the hypervisor. Collect, locate, escalate.

## Escalate
After 10 minutes: network team if the trace stops or the gateway fails, network security if it stops at a firewall,
virtualization team if the VM is off or the host is down.

## Close
Agent data flowing again and the other alerts on the host checked again.
