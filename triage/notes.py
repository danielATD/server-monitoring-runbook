"""Incident notes and the shift handover, built from alerts."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from . import catalog
from .tree import NODES

ROOT = Path(__file__).resolve().parent.parent
LEVEL = {1: "1 High", 2: "2 Medium", 3: "3 Low"}
PRIORITY = {1: "P1 Critical", 2: "P2 High", 3: "P3 Moderate", 4: "P4 Low", 5: "P5 Planning"}
URGENCY_BY_SEVERITY = {"disaster": 1, "high": 1, "average": 2, "warning": 3, "information": 3, "not classified": 3}


def load_hosts(path=ROOT / "samples" / "hosts.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_alerts(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["alerts"] if isinstance(data, dict) else data


def priority(impact, urgency):
    """The usual ITSM 3x3 matrix: impact 1 and urgency 1 is P1, impact 3 and urgency 3 is P5."""
    if impact not in (1, 2, 3) or urgency not in (1, 2, 3):
        raise ValueError("impact and urgency go from 1 (high) to 3 (low)")
    return {2: 1, 3: 2, 4: 3, 5: 4, 6: 5}[impact + urgency]


def assess(alert, hosts):
    host = hosts.get(alert["host"], {"role": "Unknown host, not in the inventory", "impact": 2, "os": "linux"})
    urgency = 1 if alert["check"] == "unreachable" else URGENCY_BY_SEVERITY.get(alert["severity"], 2)
    p = priority(host["impact"], urgency)
    return host, host["impact"], urgency, p


def parse_time(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def note(alert, hosts, done=None, now=None):
    c = catalog.get(alert["check"])
    host, impact, urgency, p = assess(alert, hosts)
    os_name = host.get("os", "linux")
    since = parse_time(alert["since"])
    esc = since + timedelta(minutes=c["escalate_after_min"])
    node = NODES[c["tree_start"]]
    lines = [
        f"Short description: {alert['title']}",
        f"Configuration item: {alert['host']} ({host['role']}, {os_name})",
        f"Source: {alert['source']} alert {alert['id']}, open since {since:%Y-%m-%d %H:%M}, last value {alert.get('value') or 'n/a'}",
        f"Impact: {LEVEL[impact]}. Urgency: {LEVEL[urgency]}. Priority: {PRIORITY[p]}.",
        "Assignment group: Server monitoring, Tier 2",
        "",
        "Steps done:" if done else "Steps to do and record here:",
    ]
    if done:
        lines += [f"  - {d}" for d in done]
    else:
        lines += [f"  [ ] {s}" for s in c["first_checks"]]
    lines += ["", f"Evidence to attach ({os_name}):"] + [f"  {cmd}" for cmd in c["evidence"][os_name]]
    lines += ["", f"Where is the fault: start the tree at '{c['tree_start']}': {node['q']}",
              f"Runbook: {c['runbook']}",
              f"Escalate to: {c['escalate_to']}, if not fixed by {esc:%H:%M} ({c['escalate_after_min']} minutes after it opened)."]
    if now is not None and now > esc:
        lines.append(f"Escalation is due: {int((now - esc).total_seconds() // 60)} minutes past the limit.")
    return "\n".join(lines) + "\n"


def handover(alerts, hosts, shift, now):
    rows = []
    for a in alerts:
        c = catalog.get(a["check"])
        host, impact, urgency, p = assess(a, hosts)
        since = parse_time(a["since"])
        age = int((now - since).total_seconds() // 60)
        esc = since + timedelta(minutes=c["escalate_after_min"])
        state = "escalate now" if now >= esc else f"escalate by {esc:%H:%M}"
        rows.append((p, a, c, age, state))
    rows.sort(key=lambda r: (r[0], -r[3]))
    count = {}
    for r in rows:
        count[r[0]] = count.get(r[0], 0) + 1
    out = [f"# Shift handover: {shift}", "", f"Written {now:%Y-%m-%d %H:%M}. Open alerts: {len(rows)}."]
    if count:
        out.append("By priority: " + ", ".join(f"{PRIORITY[k]} {v}" for k, v in sorted(count.items())) + ".")
    out += ["", "| Priority | Host | Alert | Open for | Last value | Next step | Escalation |", "|---|---|---|---|---|---|---|"]
    for p, a, c, age, state in rows:
        out.append(f"| {PRIORITY[p]} | {a['host']} | {c['title']} | {age} min | {a.get('value') or 'n/a'} | {c['first_checks'][0]} | {state}: {c['escalate_to']} |")
    out += ["", "## Notes for the next shift", ""]
    hosts_hit = sorted({r[1]["host"] for r in rows})
    for h in hosts_hit:
        checks = [r[2]["title"].lower() for r in rows if r[1]["host"] == h]
        out.append(f"- {h}: {', '.join(checks)}. {_hint(checks)}")
    if not rows:
        out.append("- Nothing open. Quiet shift.")
    return "\n".join(out) + "\n"


def _hint(checks):
    if "host unreachable" in checks and len(checks) > 1:
        return "Other alerts on this host may be stale while it is unreachable. Fix reachability first."
    if "disk almost full" in checks and "service down" in checks:
        return "A full disk can stop a service. Free space first, then check the service."
    return "Follow the runbook and update the ticket."
