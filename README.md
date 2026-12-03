# server-monitoring-runbook

[![CI](https://github.com/danielATD/server-monitoring-runbook/actions/workflows/ci.yml/badge.svg)](https://github.com/danielATD/server-monitoring-runbook/actions/workflows/ci.yml)
[![Zabbix lab](https://github.com/danielATD/server-monitoring-runbook/actions/workflows/lab.yml/badge.svg)](https://github.com/danielATD/server-monitoring-runbook/actions/workflows/lab.yml)

A small server monitoring practice, from the alert to the handover. A Zabbix lab with two Linux hosts that I
break on purpose, a Windows Server health check in PowerShell with Pester tests, a runbook per alert, an incident
note ready for the ITSM tool, a tree to find which layer failed, and a shift handover built from the open alerts.

![Zabbix with the four faults open](evidence/lab-run/shots/open-problems.png)

## The problem

A monitoring analyst on shift gets an alert and has to answer three things fast: is it real, where is the fault,
and who gets it next with what evidence. A good escalation saves the next team from asking the same questions
again. This repository is how I would do that work, tried on a lab that really breaks.

## What it does

**Zabbix lab.** `lab/docker-compose.yml` starts Zabbix 7.0 (server, PostgreSQL, web frontend on `127.0.0.1:8080`)
and two Linux hosts, `web-01` and `app-01`, each with Zabbix agent 2 and nginx as the watched service.
`lab/zbx.py provision` uses the Zabbix API to create a template with 5 items and 5 triggers, each tagged with the
check it belongs to:

| Trigger | Expression | Severity |
|---|---|---|
| High CPU | `min(system.cpu.util,1m)>85` | Average |
| Low memory | `last(vm.memory.size[pavailable])<10` | Average |
| Disk almost full | `last(vfs.fs.size[/data,pused])>90` | High |
| Service down | `last(proc.num[nginx])=0` | High |
| Host unreachable | `nodata(agent.ping,60s)=1` | Disaster |

**Real faults.** `lab/faults.sh break` fills `/data` on `web-01`, stops nginx on `web-01`, runs one busy loop per
core on `app-01`, and then disconnects `app-01` from the lab network. `lab/faults.sh fix` undoes all of it.
`lab/zbx.py collect` saves the open problems as alerts, and `lab/screenshots.py` takes screenshots of the real
Zabbix frontend with headless Chromium.

**Runbooks.** [`runbooks/`](runbooks/) has one page per alert: what to confirm, which commands give the evidence on
Windows and on Linux, what Tier 2 may fix, when to escalate and to whom, and how to close. The same data lives in
`triage/catalog.py`, so the notes and the handover always match the pages.

**Incident note.** `python -m triage note <alerts.json> --id <id>` writes a note for the ITSM tool: short
description, configuration item, impact, urgency, priority on the usual 3 by 3 matrix (P1 to P5), steps done or
to do, evidence commands for that OS, where to start in the fault tree, the runbook and the escalation deadline.

**Fault domain tree.** [`docs/fault-domain-tree.md`](docs/fault-domain-tree.md), generated from `triage/tree.py`:
yes or no questions with concrete commands (`ping`, `Test-NetConnection`, `tracert`, `traceroute -T`, `nslookup`,
`Resolve-DnsName`, `df`, `vssadmin list writers`, `esxtop`) that end in one of six layers: operating system,
virtualization, storage, backup, network or firewall. `python -m triage locate start=no console=yes local_net=yes path=yes`
walks it with your answers.

**Shift handover.** `python -m triage handover <alerts.json>` sorts the open alerts by priority and writes, for
each one, how long it has been open, the last value, the next step and the escalation time. It adds notes for the
next shift, for example that alerts on an unreachable host may be stale.

**Windows Server health check.** `windows/Invoke-ServerHealth.ps1` (module `windows/ServerHealth.psm1`) is read
only. It checks CPU, memory, every fixed disk, automatic services that are stopped (skipping the ones that stop by
design), errors in the System and Application logs grouped by source and event ID, and a pending reboot (CBS,
Windows Update, pending file renames) with the last boot time and the last installed update, to validate a patch
reboot. It prints a table or JSON and exits 0, 1 or 2, so a scheduler or a monitor can read the result.

**Linux health check.** `python -m health.linux` does the same checks on Linux (`/proc`, `systemctl --failed`,
`journalctl -p err`, `/var/run/reboot-required`) with the same output shape.

## What happened in the lab run

The lab ran on a GitHub hosted Ubuntu runner (workflow `Zabbix lab`). The files are in
[`evidence/lab-run/`](evidence/lab-run/): the fault script output, the open problems as JSON, the handover and the
incident notes built from them, and the screenshots before the faults, with the faults open and after the fix.

- Zabbix raised all five problems: disk full and service down on `web-01`, high CPU on `app-01`, `app-01`
  unreachable, and also high CPU on `web-01`.
- After the fix every problem resolved within about a minute.
- What I learned: inside a container, `system.cpu.util` reads the CPU of the whole machine, so loading `app-01`
  raised the same alert on `web-01`. On real servers each host has its own CPU. I kept it in the notes instead of
  hiding it, because the analyst has to know what a number really measures.
- The memory trigger exists but I did not cause that fault in the lab.

The Windows checks ran on a GitHub hosted Windows Server 2025 runner (workflow `CI`, job `windows`). The real
output and the Pester results are in [`evidence/windows-runner/`](evidence/windows-runner/).

## How to run it

```
cp .env.example .env                                   # Zabbix example passwords, lab only
docker compose -f lab/docker-compose.yml up -d --build
python lab/zbx.py wait && python lab/zbx.py provision   # then open http://127.0.0.1:8080 (Admin / zabbix)
bash lab/faults.sh break                               # wait 2 minutes, look at Monitoring > Problems
python lab/zbx.py collect alerts.json
python -m triage handover alerts.json
python -m triage note alerts.json --all
bash lab/faults.sh fix
docker compose -f lab/docker-compose.yml down -v

python -m triage handover samples/alerts.json --now 2026-12-07T07:20:00-05:00   # sample alerts, no lab needed
python -m health.linux
pwsh windows/Invoke-ServerHealth.ps1                    # on Windows
python -m unittest discover -s tests -v
Invoke-Pester windows/tests                            # Pester 5
```

## Tests

- 37 Python tests (priority matrix, catalog and runbook files, every branch of the tree, notes, handover, Linux
  checks, lab definitions), run on Python 3.10 to 3.13 with ruff and shellcheck.
- 15 Pester tests for the PowerShell module, with PSScriptAnalyzer, on `windows-latest`.

## Layout

```
lab/              Docker Compose lab, agent image, provisioning and collection (zbx.py), faults.sh, screenshots.py
triage/           catalog (per alert), notes (incident note and handover), tree (fault domain)
health/           Linux health check
windows/          ServerHealth.psm1, Invoke-ServerHealth.ps1 and Pester tests
runbooks/         one page per alert
docs/             fault domain tree (generated)
samples/          made up hosts and alerts
evidence/         real outputs and screenshots from the CI runs
```

## What it is not

- A lab, not production. There is no VMware ESXi, SAN or physical hardware here; the hypervisor and hardware
  commands in the tree are the ones I would run, not ones I ran in this lab.
- ServiceNow or any other ITSM is not connected. The incident note is text ready to paste into a ticket.
- The lab hosts are containers, so CPU and memory are shared with the runner (see what I learned above).
- All hosts, roles and sample alerts are made up. The passwords are the Zabbix example values.
- I built it with Claude Code as a coding assistant. I chose the checks, the faults and the escalation rules, and
  checked every result by running it.

## License

MIT
