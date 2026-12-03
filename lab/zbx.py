"""Talk to the lab Zabbix through its JSON-RPC API. Standard library only.

  python lab/zbx.py wait                 wait until the frontend answers the API
  python lab/zbx.py provision            template, items, triggers and the two hosts
  python lab/zbx.py collect OUT.json     open problems as alerts for the triage tools
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("ZABBIX_URL", "http://127.0.0.1:8080").rstrip("/") + "/api_jsonrpc.php"
USER = os.environ.get("ZABBIX_USER", "Admin")
PASSWORD = os.environ.get("ZABBIX_PASSWORD", "zabbix")
TEMPLATE = "Lab Linux health"
GROUP = "Lab servers"
HOSTS = {"web-01": "Web server for the customer portal", "app-01": "Application server for order processing"}

# key, name, value_type (0 float, 3 integer), units
ITEMS = [
    ("agent.ping", "Agent ping", 3, ""),
    ("system.cpu.util", "CPU utilization", 0, "%"),
    ("vm.memory.size[pavailable]", "Memory available", 0, "%"),
    ("vfs.fs.size[/data,pused]", "Disk used on /data", 0, "%"),
    ("proc.num[nginx]", "nginx processes", 3, ""),
]
T = TEMPLATE
# name, expression, priority (2 warning, 3 average, 4 high, 5 disaster), check tag
TRIGGERS = [
    ("High CPU on {HOST.NAME}: over 85% for 1 minute", f"min(/{T}/system.cpu.util,1m)>85", 3, "cpu"),
    ("Low memory on {HOST.NAME}: under 10% available", f"last(/{T}/vm.memory.size[pavailable])<10", 3, "memory"),
    ("Disk almost full on {HOST.NAME}: /data over 90%", f"last(/{T}/vfs.fs.size[/data,pused])>90", 4, "disk"),
    ("Service down on {HOST.NAME}: nginx is not running", f"last(/{T}/proc.num[nginx])=0", 4, "service"),
    ("Host unreachable: {HOST.NAME} sent no data for 1 minute", f"nodata(/{T}/agent.ping,60s)=1", 5, "unreachable"),
]


def call(method, params, token=None):
    body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json-rpc"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        out = json.load(r)
    if "error" in out:
        raise RuntimeError(f"{method}: {out['error']}")
    return out["result"]


def login():
    return call("user.login", {"username": USER, "password": PASSWORD})


def wait(seconds=300):
    end = time.time() + seconds
    while time.time() < end:
        try:
            call("apiinfo.version", {})
            login()
            return
        except Exception:  # noqa: BLE001 the frontend is still starting
            time.sleep(5)
    raise SystemExit("Zabbix API did not answer in time")


def provision():
    tok = login()
    tgroup = call("templategroup.get", {"filter": {"name": ["Templates"]}}, tok)[0]["groupid"]
    old = call("template.get", {"filter": {"host": [TEMPLATE]}}, tok)
    if old:
        print("already provisioned")
        return
    tid = call("template.create", {"host": TEMPLATE, "groups": [{"groupid": tgroup}]}, tok)["templateids"][0]
    for key, name, vtype, units in ITEMS:
        call("item.create", {"hostid": tid, "name": name, "key_": key, "type": 0, "value_type": vtype,
                             "units": units, "delay": "10s"}, tok)
    for name, expr, prio, check in TRIGGERS:
        call("trigger.create", {"description": name, "expression": expr, "priority": prio,
                                "tags": [{"tag": "check", "value": check}]}, tok)
    found = call("hostgroup.get", {"filter": {"name": [GROUP]}}, tok)
    gid = found[0]["groupid"] if found else call("hostgroup.create", {"name": GROUP}, tok)["groupids"][0]
    for host, role in HOSTS.items():
        call("host.create", {
            "host": host, "description": role, "groups": [{"groupid": gid}], "templates": [{"templateid": tid}],
            "interfaces": [{"type": 1, "main": 1, "useip": 0, "ip": "", "dns": host, "port": "10050"}],
        }, tok)
    # The server's own host has no agent in this lab. Disable it so it does not raise noise.
    for h in call("host.get", {"output": ["hostid"], "filter": {"host": ["Zabbix server"]}}, tok):
        call("host.update", {"hostid": h["hostid"], "status": 1}, tok)
    print(f"template {TEMPLATE}: {len(ITEMS)} items, {len(TRIGGERS)} triggers; hosts: {', '.join(HOSTS)}")


SEVERITY = {"0": "not classified", "1": "information", "2": "warning", "3": "average", "4": "high", "5": "disaster"}


def shown_value(check, item):
    if check == "unreachable":
        return "no data"
    raw = item.get("lastvalue", "")
    try:
        num = float(raw)
        raw = f"{num:.0f}" if num.is_integer() else f"{num:.1f}"
    except ValueError:
        pass
    return f"{raw}{item.get('units', '')}"


def collect(path):
    tok = login()
    gid = call("hostgroup.get", {"output": ["groupid"], "filter": {"name": [GROUP]}}, tok)[0]["groupid"]
    trig = call("trigger.get", {
        "groupids": [gid], "output": ["triggerid", "description", "priority", "lastchange", "value"],
        "filter": {"value": 1}, "monitored": True, "expandDescription": True,
        "selectHosts": ["host"], "selectTags": "extend", "selectItems": ["key_", "lastvalue", "units"],
    }, tok)
    alerts = []
    for t in trig:
        tags = {x["tag"]: x["value"] for x in t["tags"]}
        item = t["items"][0] if t["items"] else {}
        alerts.append({
            "id": f"ZBX-{t['triggerid']}",
            "host": t["hosts"][0]["host"],
            "check": tags.get("check", "unknown"),
            "severity": SEVERITY[t["priority"]],
            "title": t["description"],
            "since": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(int(t["lastchange"]))),
            "value": shown_value(tags.get("check"), item),
            "item": item.get("key_", ""),
            "source": "zabbix",
        })
    alerts.sort(key=lambda a: (a["severity"], a["host"]))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"collected": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "alerts": alerts}, f, indent=2)
    print(f"{len(alerts)} open problems written to {path}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "wait":
        wait()
    elif cmd == "provision":
        provision()
    elif cmd == "collect":
        collect(sys.argv[2])
    else:
        raise SystemExit(__doc__)
