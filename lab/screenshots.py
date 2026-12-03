"""Screenshots of the real Zabbix frontend, taken with headless Chromium (Playwright for Python).

  python lab/screenshots.py OUT_DIR PREFIX
PREFIX names the moment, for example "open" while the faults are active or "resolved" after the fix.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

BASE = os.environ.get("ZABBIX_URL", "http://127.0.0.1:8080").rstrip("/")
USER = os.environ.get("ZABBIX_USER", "Admin")
PASSWORD = os.environ.get("ZABBIX_PASSWORD", "zabbix")


def api(method, params, token=None):
    req = urllib.request.Request(BASE + "/api_jsonrpc.php", json.dumps(
        {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode(),
        {"Content-Type": "application/json-rpc"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["result"]


def ids():
    tok = api("user.login", {"username": USER, "password": PASSWORD})
    hosts = {h["host"]: h["hostid"] for h in api("host.get", {"output": ["host"]}, tok)}
    items = {(i["hosts"][0]["host"], i["key_"]): i["itemid"] for i in api(
        "item.get", {"output": ["key_"], "selectHosts": ["host"], "templated": False}, tok)}
    tpl = api("template.get", {"output": ["templateid"], "filter": {"host": ["Lab Linux health"]}}, tok)[0]["templateid"]
    return hosts, items, tpl


def main(out, prefix):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    hosts, items, tpl = ids()
    pages = {
        "problems": "zabbix.php?action=problem.view&filter_set=1&show=1",
        "problems-history": "zabbix.php?action=problem.view&filter_set=1&show=2&from=now-1h&to=now",
        "hosts": "zabbix.php?action=host.view&filter_set=1",
        "latest-web-01": f"zabbix.php?action=latest.view&filter_set=1&hostids%5B%5D={hosts['web-01']}",
        "latest-app-01": f"zabbix.php?action=latest.view&filter_set=1&hostids%5B%5D={hosts['app-01']}",
        "graph-cpu-app-01": f"history.php?action=showgraph&itemids%5B%5D={items[('app-01', 'system.cpu.util')]}&from=now-15m&to=now",
        "graph-disk-web-01": f"history.php?action=showgraph&itemids%5B%5D={items[('web-01', 'vfs.fs.size[/data,pused]')]}&from=now-15m&to=now",
        "triggers-template": f"zabbix.php?action=trigger.list&context=template&filter_set=1&filter_hostids%5B%5D={tpl}",
        "items-template": f"zabbix.php?action=item.list&context=template&filter_set=1&filter_hostids%5B%5D={tpl}",
    }
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 860}, device_scale_factor=2)
        pg.goto(BASE + "/index.php")
        pg.fill("#name", USER)
        pg.fill("#password", PASSWORD)
        pg.click("#enter")
        pg.wait_for_load_state("networkidle")
        for name, path in pages.items():
            pg.goto(f"{BASE}/{path}")
            pg.wait_for_load_state("networkidle")
            # Fold the filter forms away so the screenshot shows the data, not the search form.
            pg.add_style_tag(content=".tabfilter-content-container, .filter-container { display: none !important; }")
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(out / f"{prefix}-{name}.png"), full_page=True)
            table = pg.locator("table.list-table:visible").first
            if table.count():
                try:
                    table.screenshot(path=str(out / f"{prefix}-{name}-table.png"), timeout=5000)
                except PlaywrightError as err:
                    print("no table crop for", name, str(err).splitlines()[0])
            print("saved", f"{prefix}-{name}.png")
        b.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
