# Service down

Fires when the watched service is not running. In the lab: no `nginx` process on `web-01`.

## Confirm
1. The service state and the port: is it stopped, or running but not answering?
2. Is the disk full? A full disk is a common reason a service stops. Check it first.

## Evidence
- Windows: `Get-Service -Name <name>`; Service Control Manager events (7031, 7034) of the last 2 hours; `Test-NetConnection <host> -Port <port>`.
- Linux: `systemctl status <name> --no-pager`; `journalctl -u <name> -n 50 --no-pager`; `ss -ltnp | grep <port>`.

## Tier 2 may
- One restart, if this runbook or the service's own runbook allows it. Watch it for 5 minutes.
- If it stops again, do not restart a second time. Escalate with the log lines.

## Escalate
After 15 minutes, or at the second failure: application owner, with the server team copied.

## Close
Running and answering for 15 minutes, the log line that explains the stop in the ticket.
