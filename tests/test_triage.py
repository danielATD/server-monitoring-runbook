import unittest
from datetime import datetime
from pathlib import Path

from triage import catalog, notes, tree
from triage.__main__ import main

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime.fromisoformat("2026-12-07T07:20:00-05:00")


class Priority(unittest.TestCase):
    def test_matrix_corners(self):
        self.assertEqual(notes.priority(1, 1), 1)
        self.assertEqual(notes.priority(3, 3), 5)
        self.assertEqual(notes.priority(1, 3), 3)
        self.assertEqual(notes.priority(2, 2), 3)
        self.assertEqual(notes.priority(2, 3), 4)

    def test_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            notes.priority(0, 2)

    def test_unreachable_is_always_urgent(self):
        hosts = notes.load_hosts()
        a = {"host": "app-01", "check": "unreachable", "severity": "warning"}
        _, impact, urgency, p = notes.assess(a, hosts)
        self.assertEqual((impact, urgency, p), (2, 1, 2))

    def test_unknown_host_gets_medium_impact(self):
        _, impact, _, _ = notes.assess({"host": "nope", "check": "cpu", "severity": "average"}, {})
        self.assertEqual(impact, 2)


class Catalog(unittest.TestCase):
    def test_every_check_has_a_runbook_file_and_both_os(self):
        for name, c in catalog.CHECKS.items():
            self.assertTrue((ROOT / c["runbook"]).is_file(), name)
            self.assertTrue(c["evidence"]["windows"] and c["evidence"]["linux"], name)
            self.assertIn(c["tree_start"], tree.NODES, name)
            self.assertGreater(c["escalate_after_min"], 0)

    def test_unknown_check(self):
        with self.assertRaises(KeyError):
            catalog.get("coffee")


class Tree(unittest.TestCase):
    def test_every_branch_ends_in_a_layer_or_a_node(self):
        for n in tree.NODES.values():
            for nxt in (n["yes"], n["no"]):
                self.assertTrue(nxt[1:] in tree.LAYERS if nxt.startswith("@") else nxt in tree.NODES)
            self.assertTrue(n["windows"] and n["linux"])

    def test_all_six_layers_reachable(self):
        ends = {n[w][1:] for n in tree.NODES.values() for w in ("yes", "no") if n[w].startswith("@")}
        self.assertEqual(ends, set(tree.LAYERS))

    def test_vm_powered_off_is_virtualization(self):
        _, layer = tree.locate({"start": False, "console": False})
        self.assertEqual(layer, "virtualization")

    def test_trace_stops_at_firewall(self):
        _, layer = tree.locate({"start": False, "console": True, "local_net": True, "path": True})
        self.assertEqual(layer, "firewall")

    def test_no_gateway_is_network(self):
        _, layer = tree.locate({"start": False, "console": True, "local_net": False})
        self.assertEqual(layer, "network")

    def test_disk_not_from_files_is_storage(self):
        _, layer = tree.locate({"start": True, "reach": True, "disk": False})
        self.assertEqual(layer, "storage")

    def test_backup_window(self):
        _, layer = tree.locate({"start": True, "reach": False, "backup": True})
        self.assertEqual(layer, "backup")

    def test_missing_answer_names_the_question(self):
        with self.assertRaisesRegex(ValueError, "console"):
            tree.locate({"start": False})

    def test_doc_is_generated_from_code(self):
        self.assertEqual((ROOT / "docs" / "fault-domain-tree.md").read_text(encoding="utf-8"), tree.markdown())


class Notes(unittest.TestCase):
    def setUp(self):
        self.alerts = notes.load_alerts(ROOT / "samples" / "alerts.json")
        self.hosts = notes.load_hosts()

    def by_id(self, i):
        return next(a for a in self.alerts if a["id"] == i)

    def test_note_has_itsm_fields(self):
        text = notes.note(self.by_id("SAMPLE-101"), self.hosts, now=NOW)
        for field in ("Short description:", "Configuration item: sql-01", "Impact: 1 High", "Urgency: 1 High",
                      "Priority: P1 Critical", "Evidence to attach (windows):", "Get-PSDrive", "Escalate to:", "Runbook: runbooks/disk-full.md"):
            self.assertIn(field, text)
        self.assertIn("if not fixed by 07:28", text)
        self.assertNotIn("Escalation is due", text)

    def test_note_flags_overdue_escalation(self):
        text = notes.note(self.by_id("SAMPLE-103"), self.hosts, now=NOW)
        self.assertIn("Escalation is due: 5 minutes past the limit.", text)
        self.assertIn("start the tree at 'start'", text)

    def test_note_records_steps_done(self):
        text = notes.note(self.by_id("SAMPLE-104"), self.hosts, done=["Restarted once at 07:10, stopped again at 07:12"], now=NOW)
        self.assertIn("Steps done:", text)
        self.assertIn("  - Restarted once at 07:10", text)
        self.assertNotIn("[ ]", text)

    def test_handover_orders_by_priority_and_counts(self):
        text = notes.handover(self.alerts, self.hosts, "Day shift", NOW)
        self.assertIn("Open alerts: 5.", text)
        self.assertIn("By priority: P1 Critical 3, P3 Moderate 1, P4 Low 1.", text)
        rows = [ln for ln in text.splitlines() if ln[:4] in ("| P1", "| P2", "| P3", "| P4", "| P5")]
        self.assertTrue(rows[0].startswith("| P1"))
        self.assertTrue(rows[-1].startswith("| P4"))
        self.assertIn("Fix reachability first.", text)

    def test_handover_empty(self):
        self.assertIn("Nothing open.", notes.handover([], self.hosts, "Night", NOW))

    @unittest.skipUnless((ROOT / "evidence" / "lab-run" / "problems.json").exists(), "lab run not saved yet")
    def test_reads_zabbix_shape(self):
        alerts = notes.load_alerts(ROOT / "evidence" / "lab-run" / "problems.json")
        self.assertTrue(alerts)
        for a in alerts:
            catalog.get(a["check"])
            self.assertEqual(a["source"], "zabbix")


class Cli(unittest.TestCase):
    def test_locate(self):
        self.assertEqual(main(["locate", "start=no", "console=no"]), 0)

    def test_locate_missing(self):
        self.assertEqual(main(["locate", "start=no"]), 2)

    def test_note_needs_id(self):
        self.assertEqual(main(["note", str(ROOT / "samples" / "alerts.json"), "--now", "2026-12-07T07:20:00-05:00"]), 2)


if __name__ == "__main__":
    unittest.main()
