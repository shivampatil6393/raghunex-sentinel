import copy
import unittest
from sentinel import load_project, offline, build, validate, extract_response, dashboard, ROOT

class SentinelTests(unittest.TestCase):
    def setUp(self):
        self.project=load_project(ROOT/"data/project.json")
        self.draft=offline(self.project)
    def test_counts_and_priority(self):
        result=build(self.project,self.draft,"offline")
        self.assertEqual(result["counts"],{"done":2,"open":3,"planned":1})
        self.assertEqual(result["review_queue"][0]["id"],"DEV-102")
        self.assertTrue(all(r["approval"]=="pending" for r in result["review_queue"]))
        self.assertEqual(result["external_actions"],0)
    def test_reject_invented_record(self):
        self.draft["rows"][0]["id"]="fake"
        with self.assertRaises(ValueError): validate(self.project,self.draft)
    def test_reject_changed_state(self):
        self.draft["rows"][1]["state"]="done"
        with self.assertRaises(ValueError): validate(self.project,self.draft)
    def test_reject_missing_duplicate(self):
        self.draft["rows"][1]=copy.deepcopy(self.draft["rows"][0])
        with self.assertRaises(ValueError): validate(self.project,self.draft)
    def test_response_format(self):
        import json
        raw=json.dumps({"result":{"payloads":[{"text":json.dumps(self.draft)}]}})
        self.assertEqual(extract_response(raw),self.draft)
    def test_escapes_html(self):
        self.draft["headline"]="<script>alert(1)</script>"
        self.assertNotIn("<script>",dashboard(build(self.project,self.draft,"offline")))

if __name__=="__main__": unittest.main()
