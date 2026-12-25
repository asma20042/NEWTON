import unittest
from pathlib import Path
from audit_locked import locked_packages, audit
BASE=Path(__file__).resolve().parent
class AuditTests(unittest.TestCase):
    def test_exact_lock_and_clean_response(self):
        names=locked_packages(BASE)
        self.assertGreaterEqual(len(names),15)
        audit(BASE,lambda req:{"results":[{} for _ in req["queries"]]})
    def test_reported_issue_blocks(self):
        def query(req):
            r=[{} for _ in req["queries"]]
            r[0]={"vulns":[{"id":"TEST-ADVISORY"}]}
            return {"results":r}
        with self.assertRaisesRegex(RuntimeError,"TEST-ADVISORY"):audit(BASE,query)
    def test_incomplete_response_blocks(self):
        with self.assertRaises(RuntimeError):audit(BASE,lambda _:{"results":[]})
    def test_pagination_blocks(self):
        def query(req):return {"results":[{"next_page_token":"x"}]+[{} for _ in req["queries"][1:]]}
        with self.assertRaises(RuntimeError):audit(BASE,query)
if __name__=="__main__":unittest.main()
