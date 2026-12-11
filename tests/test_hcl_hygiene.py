import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = ("slo", "savedsearch")
TF_DIRS = [os.path.join(ROOT, "terraform", "modules", m) for m in MODULES] + [
    os.path.join(ROOT, "terraform", "environments", "dev")
]

OCID_RE = re.compile(r"ocid1\.[a-z0-9]+\.oc1\.[a-z0-9-]+\.[a-z0-9]{20,}", re.I)
KEY_RE = re.compile(r"BEGIN (RSA |EC )?PRIVATE KEY-----\n[A-Za-z0-9+/=]{40,}")


def tf_files():
    for base in TF_DIRS:
        for dirpath, _dirs, files in os.walk(base):
            for name in files:
                if name.endswith(".tf"):
                    yield os.path.join(dirpath, name)


class TestNoSecrets(unittest.TestCase):
    def test_no_real_ocids(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertEqual(OCID_RE.findall(fh.read()), [], path)

    def test_no_key_material(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertIsNone(KEY_RE.search(fh.read()), path)

    def test_tfvars_not_committed(self):
        self.assertFalse(os.path.exists(os.path.join(TF_DIRS[2], "terraform.tfvars")))


class TestStructure(unittest.TestCase):
    def test_module_files(self):
        for base in TF_DIRS[:2]:
            for name in ("versions.tf", "variables.tf", "main.tf", "outputs.tf"):
                self.assertTrue(os.path.exists(os.path.join(base, name)), base + "/" + name)

    def test_three_alarms(self):
        with open(os.path.join(TF_DIRS[0], "main.tf")) as fh:
            body = fh.read()
        self.assertEqual(body.count('resource "oci_monitoring_alarm"'), 3)
        for name in ("fast_burn", "slow_burn", "budget_exhausted"):
            self.assertIn(name, body)

    def test_alarms_are_enabled(self):
        with open(os.path.join(TF_DIRS[0], "main.tf")) as fh:
            body = fh.read()
        self.assertEqual(body.count("is_enabled            = true"), 3)

    def test_saved_search_has_query(self):
        with open(os.path.join(TF_DIRS[1], "main.tf")) as fh:
            body = fh.read()
        self.assertIn("oci_logging_log_saved_search", body)
        self.assertIn("query", body)

    def test_environment_wires_modules(self):
        with open(os.path.join(TF_DIRS[2], "main.tf")) as fh:
            body = fh.read()
        for mod in MODULES:
            self.assertRegex(body, r'source\s*=\s*"../../modules/%s"' % mod)

    def test_workflow_exists(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, ".github", "workflows", "ci.yml")))


if __name__ == "__main__":
    unittest.main()
