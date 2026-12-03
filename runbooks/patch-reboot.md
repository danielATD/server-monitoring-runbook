# Reboot pending after patching

Fires when the health check finds a pending reboot (CBS, Windows Update or pending file renames) after a patch window.

## Confirm
1. Which change or patch window covers this server, and is the reboot approved inside it?
2. Which updates went in: `Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5`.

## Validate the reboot
After the reboot, run `windows/Invoke-ServerHealth.ps1` and check:
- `Reboot pending` is `no` and the last boot time is inside the window.
- `Automatic services stopped` is 0.
- No new errors in `Event log errors` since the boot.
Linux: `uptime -s`, `/var/run/reboot-required` gone, `systemctl --failed` empty.

## Escalate
If the window ends without the reboot, or a service does not start after it: the change owner.

## Close
Health check output pasted in the change, with the boot time.
