# Errors in the event log

Fires when System and Application have more errors than usual in 24 hours.

## Confirm
1. Group them: `Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddHours(-24)} | Group-Object ProviderName,Id | Sort-Object Count -Descending`.
   One error repeated 200 times is one problem.
2. Match the time of the first error with other alerts on the host (disk, service, reboot).

## Evidence
The top three source and ID pairs with counts, and the full text of one of each.

## Tier 2 may
- Search the knowledge base for the source and ID and follow a known fix that is approved for Tier 2.

## Escalate
After 60 minutes without a known fix: server team (Tier 3).

## Close
Cause written down. If it was new, a knowledge article draft for the next shift.
