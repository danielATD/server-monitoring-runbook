import ast
import re
import unittest
from pathlib import Path

from triage import catalog

ROOT = Path(__file__).resolve().parent.parent


def lab_constants():
    tree = ast.parse((ROOT / "lab" / "zbx.py").read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("ITEMS", "HOSTS"):
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


class Lab(unittest.TestCase):
    def test_frontend_only_on_localhost(self):
        compose = (ROOT / "lab" / "docker-compose.yml").read_text(encoding="utf-8")
        ports = re.findall(r'-\s*"([^"]+)"', compose)
        self.assertTrue(ports)
        for p in ports:
            self.assertTrue(p.startswith("127.0.0.1:"), p)

    def test_trigger_tags_have_runbooks(self):
        text = (ROOT / "lab" / "zbx.py").read_text(encoding="utf-8")
        tags = re.findall(r'\d, "(\w+)"\),\n', text)
        self.assertEqual(set(tags), {"cpu", "memory", "disk", "service", "unreachable"})
        for t in tags:
            catalog.get(t)

    def test_two_hosts_and_the_items(self):
        c = lab_constants()
        self.assertEqual(set(c["HOSTS"]), {"web-01", "app-01"})
        keys = {i[0] for i in c["ITEMS"]}
        self.assertTrue({"agent.ping", "system.cpu.util", "proc.num[nginx]"} <= keys)

    def test_no_real_secrets_in_example_env(self):
        env = (ROOT / ".env.example").read_text(encoding="utf-8")
        values = dict(ln.split("=", 1) for ln in env.splitlines() if ln and not ln.startswith("#"))
        self.assertEqual(values["POSTGRES_PASSWORD"], "zabbix")
        self.assertEqual(values["ZABBIX_PASSWORD"], "zabbix")


if __name__ == "__main__":
    unittest.main()
