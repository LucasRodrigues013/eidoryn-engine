"""Targeted regression cases, no narrative or reserved evaluation data."""
import json,unittest
from unittest.mock import patch
from copy import deepcopy
from eidoryn.core import RuleError,digest
from eidoryn.engine6 import text_hash
from eidoryn.engine6_adaptive import feedback,learning_summary
from eidoryn.engine6_codex_provenance import pointer_value,verify_claim

class ConvergenceTests(unittest.TestCase):
    def item(self,case,kind="suggestion",severity="minor"):
        raw="Revisar a apresentação."
        return feedback({"path":case+".json","sha256":text_hash(raw)},raw,0,len(raw),"editorial",kind,"presentation",severity,case,"layout")
    def test_suggestions_not_incidents(self):
        a,b=self.item("case1"),self.item("case2")
        s=learning_summary([a,b,a])
        self.assertEqual(s["issues"],[])
        self.assertEqual(s["suggestions"],sorted([a["sha256"],b["sha256"]]))
        self.assertEqual(s["duplicates"],1)
    def test_mixed_feedback_counts_only_actual_incidents(self):
        a,b,c=self.item("case1"),self.item("case2","criticism"),self.item("case3","correction")
        s=learning_summary([a,b,c])
        self.assertEqual(s["issues"][0]["distinct_cases"],2)
        self.assertEqual(s["suggestions"],[a["sha256"]])
    def test_nested_digest_required(self):
        a=self.item("case1","criticism")
        a["feedback"]["literal"]="Alterado"
        a["sha256"]=digest({k:v for k,v in a.items() if k!="sha256"})
        with self.assertRaises(RuleError):learning_summary([a])
    def test_strict_array_and_escape(self):
        doc={"items":[3,4],"a~2":5,"a/b":{"~c":[7]}}
        self.assertEqual(pointer_value(doc,"/a~1b/~0c/0"),7)
        for ptr in ("/items/-1","/items/01","/items/+1","/items/2","/items/-","/a~2","/missing","/items/0/foo"):
            with self.subTest(ptr=ptr),self.assertRaises(RuleError):pointer_value(doc,ptr)
    def test_type_exact_claim(self):
        raw=json.dumps({"value":True});ref={"path":"source.json","sha256":text_hash(raw)}
        a={"source":ref,"pointer":"/value","value":1,"value_sha256":digest(1),"classification":"DRAFT_NON_CANON"}
        with patch("eidoryn.engine6_codex_provenance.g.read",return_value=raw.encode()):
            with self.assertRaises(RuleError):verify_claim(".",a,{})
            a["value"]=True;a["value_sha256"]=digest(True)
            self.assertEqual(verify_claim(".",a,{}),"SOURCE_VALUE_VERIFIED_NOT_SEMANTIC_PROOF")
    def test_bool_offset_rejected(self):
        raw="abc";a={"source":{"path":"source.md","sha256":text_hash(raw)},"pointer":"/literal/True:2","span":[True,2],"quote":"b","value":"b","value_sha256":digest("b"),"classification":"DRAFT_NON_CANON"}
        with patch("eidoryn.engine6_codex_provenance.g.read",return_value=raw.encode()):
            with self.assertRaises(RuleError):verify_claim(".",a,{})
if __name__=="__main__":unittest.main()
