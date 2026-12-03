import unittest
from datetime import datetime

from health import linux


class LinuxHealth(unittest.TestCase):
    def test_status_limits(self):
        self.assertEqual(linux.status(10, 80, 95), "OK")
        self.assertEqual(linux.status(80, 80, 95), "WARN")
        self.assertEqual(linux.status(99, 80, 95), "CRIT")

    def test_cpu_percent(self):
        a = "cpu  100 0 100 800 0 0 0 0 0 0"
        b = "cpu  200 0 200 1400 0 0 0 0 0 0"
        self.assertEqual(linux.cpu_percent(a, b), 25.0)

    def test_memory(self):
        text = "MemTotal:       1000 kB\nMemFree:          50 kB\nMemAvailable:     100 kB\n"
        self.assertEqual(linux.memory_used_percent(text), 90.0)

    def test_mounts_skip_virtual_and_duplicates(self):
        text = ("/dev/sda1 / ext4 rw 0 0\nproc /proc proc rw 0 0\ntmpfs /run tmpfs rw 0 0\n"
                "/dev/sda1 /var/lib/docker ext4 rw 0 0\n/dev/sdb1 /data xfs rw 0 0\n")
        self.assertEqual(linux.real_mounts(text), ["/", "/data"])

    def test_failed_units(self):
        r = linux.check_failed_units("nginx.service loaded failed failed A high performance web server\n")
        self.assertEqual((r["status"], r["value"], r["detail"]), ("CRIT", "1", "nginx.service"))
        self.assertEqual(linux.check_failed_units("")["status"], "OK")

    def test_errors(self):
        self.assertEqual(linux.check_errors("x\n" * 25)["status"], "WARN")
        self.assertEqual(linux.check_errors("")["value"], "0")

    def test_reboot(self):
        r = linux.check_reboot("/nonexistent/flag", "3600.0 100.0", datetime(2026, 12, 7, 8, 0))
        self.assertEqual(r["status"], "OK")
        self.assertIn("last boot 2026-12-07 07:00", r["detail"])

    def test_exit_code(self):
        self.assertEqual(linux.exit_code([{"status": "OK"}]), 0)
        self.assertEqual(linux.exit_code([{"status": "OK"}, {"status": "WARN"}]), 1)
        self.assertEqual(linux.exit_code([{"status": "WARN"}, {"status": "CRIT"}]), 2)

    def test_runs_on_this_machine(self):
        res = linux.collect()
        self.assertGreaterEqual(len(res), 5)
        self.assertTrue(all(r["status"] in ("OK", "WARN", "CRIT") for r in res))


if __name__ == "__main__":
    unittest.main()
