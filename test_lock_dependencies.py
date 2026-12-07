import unittest
import copy
from lock_dependencies import build_lock, direct_pins

class LockTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "version": "1",
            "environment": {"sys_platform": "win32", "python_version": "3.11", "implementation_name": "cpython"},
            "install": [{
                "metadata": {"name": "Foo", "version": "1.2"},
                "is_direct": False, "is_yanked": False,
                "download_info": {"url": "https://files.pythonhosted.org/packages/foo.whl", "archive_info": {"hashes": {"sha256": "a"*64}}},
            }]
        }
    def test_valid_pin(self):
        self.assertIn("foo==1.2 --hash=sha256:"+"a"*64, build_lock(self.report, {"foo":"1.2"}))
    def test_reject_wrong_pin(self):
        with self.assertRaises(ValueError): build_lock(self.report, {"foo":"1.3"})
    def test_reject_untrusted_host(self):
        self.report["install"][0]["download_info"]["url"] = "https://example.org/foo.whl"
        with self.assertRaises(ValueError): build_lock(self.report, {"foo":"1.2"})
    def test_reject_bad_hash(self):
        self.report["install"][0]["download_info"]["archive_info"]["hashes"]["sha256"] = "0"
        with self.assertRaises(ValueError): build_lock(self.report, {"foo":"1.2"})
    def test_reject_unpinned_requirements(self):
        with self.assertRaises(ValueError): direct_pins("Foo>=1.2")
    def test_reject_other_platform(self):
        self.report["environment"]["sys_platform"] = "linux"
        with self.assertRaises(ValueError): build_lock(self.report, {"foo":"1.2"})

if __name__ == "__main__":
    unittest.main()
