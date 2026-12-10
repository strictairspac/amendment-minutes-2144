from unittest import TestCase

from app.domain.contracts import POLICY, RECORDS
from app.domain.engine import evaluate
from app.domain.workflow import apply

CONTEXT = {"actor": "demo-viewer", "role": "viewer", "generation": 1, "revision": 1}


class WorkflowTests(TestCase):
    def result(self, query, records=RECORDS, policy=POLICY):
        return evaluate(query, records, policy, CONTEXT)

    def test_live_change_recomputes_result(self):
        query = {'motion': 'R-17', 'text': 'dues'}
        change = apply('issue_amendment', {'citation': 'MN-R1@1#1', 'recorded_by': 'MIN-284', 'answer': 'Renewal contributions move to May.'}, RECORDS, POLICY, CONTEXT)
        by_id = {row["id"]: row for row in RECORDS}
        for record in change.get("changes", []):
            if record.get("withdrawn"):
                by_id.pop(record["id"], None)
            else:
                by_id[record["id"]] = record
        before = self.result(query)["items"]
        after = self.result(query, list(by_id.values()), change.get("policy", POLICY))["items"]
        key = lambda matches: matches[0]["id"] if matches else None
        self.assertEqual(key(after), 'MN-R1-e2@2#1')
        self.assertNotEqual(key(before), key(after))

    def test_reference_restricts_same_motion(self):
        query = {'text': 'payment', 'followup': 'MN-R1@1#1'}
        result = self.result(query)
        self.assertEqual(result["items"][0]["motion"], 'R-17')

    def test_hidden_reference_is_unavailable(self):
        query = {'text': 'reserve', 'followup': 'MN-PRIV@1#3'}
        result = self.result(query)
        self.assertEqual(result["status"], 'citation_unavailable')

    def test_clashing_motion_asks_for_clarification(self):
        query = {'text': 'renewals'}
        result = self.result(query)
        self.assertEqual(result["status"], 'ask_motion_number')

    def test_reference_conflicting_explicit_motion(self):
        query = {'text': 'dues', 'followup': 'MN-R1@1#1', 'motion': 'L-22'}
        result = self.result(query)
        self.assertEqual(result["items"], [])

    def test_exact_reference_required(self):
        query = {'text': 'dues', 'followup': 'MN-R1'}
        result = self.result(query)
        self.assertEqual(result["status"], 'citation_unavailable')

    def test_reject_metadata_shape(self):
        query = {'motion': []}
        with self.assertRaises(ValueError):
            self.result(query)

    def test_specific_topic_includes_source(self):
        query = {'motion': 'R-17', 'text': 'dues'}
        result = self.result(query)
        self.assertEqual(result["items"][0]["source"], 'MN-R1')

    def test_stale_citation_cannot_edit(self):
        payload = {'citation': 'MN-R1@0#1', 'recorded_by': 'MIN-284', 'answer': 'Renewal contributions move to May.'}
        with self.assertRaisesRegex(ValueError, '失效'):
            apply('issue_amendment', payload, RECORDS, POLICY, CONTEXT)
