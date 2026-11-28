import unittest
from eidoryn.core import RuleError
from eidoryn import excellence
from eidoryn.engine6_narrative import diagnostics,compare_metrics,day_metrics,review_packet,paired_protocol,DIMENSIONS

class NarrativeTests(unittest.TestCase):
    prose="O vento trouxe cheiro de chuva.\n— Vamos voltar antes do anoitecer.\nA viajante recolheu a capa."
    def packet(self):
        s=[{"id":"s1","start":0,"end":len(self.prose),"mode":"NATURAL","objective":"retornar","change":"preparação concluída","consequence":"partida possível","authorization":"retornar"}]
        r={d:{"status":"held","reason":"Não existe necessidade de impor esta dimensão nesta cena"} for d in DIMENSIONS}
        r["dialogue"]={"status":"applied","reason":"O diálogo manifesta uma intenção específica de retorno","evidence":"Vamos voltar antes do anoitecer."}
        menu={"selected":None,"free_action":True,"options":[],"authorization_literal":"retornar"}
        return s,r,menu
    def test_legacy_count_preserved(self):
        p="# Capítulo\n*12:30 · Local*\n"+self.prose
        r=compare_metrics(p);self.assertEqual(r["legacy"]["words"],r["candidate"]["words"])
        self.assertEqual(r["legacy"]["dialogue_line_words"],r["candidate"]["dialogue_line_words"])
        self.assertIsNone(r["candidate"]["literary_score"])
    def test_character_count(self):
        r=diagnostics(self.prose);self.assertEqual(r["characters"],len(self.prose))
        self.assertEqual(r["characters_without_whitespace"],sum(not c.isspace() for c in self.prose))
    def test_day_slices(self):
        s=[{"day":2,"line":1},{"day":3,"line":3}]
        r=day_metrics(self.prose,s,2,3);self.assertEqual(r["words"],excellence.narrative_words(self.prose))
        self.assertEqual(r["days"]["3"]["characters"],len("A viajante recolheu a capa."))
    def test_review_no_quota(self):
        s,r,m=self.packet();p=review_packet(self.prose,s,r,"authorized_continuation",m,"retornar")
        self.assertFalse(p["certified"]);self.assertFalse(p["metrics"]["references"]["quota_enforced"])
        self.assertEqual(p["reviews"]["action"]["status"],"held")
    def test_missing_dimension(self):
        s,r,m=self.packet();del r["emotion"]
        with self.assertRaises(RuleError):review_packet(self.prose,s,r,"authorized_continuation",m,"retornar")
    def test_forged_quote(self):
        s,r,m=self.packet();r["dialogue"]["evidence"]="Esta fala nunca foi narrada."
        with self.assertRaises(RuleError):review_packet(self.prose,s,r,"authorized_continuation",m,"retornar")
    def test_unreviewed_tail(self):
        s,r,m=self.packet();s[0]["end"]-=5
        with self.assertRaises(RuleError):review_packet(self.prose,s,r,"authorized_continuation",m,"retornar")
    def test_authorization_mismatch(self):
        s,r,m=self.packet();s[0]["authorization"]="outro objetivo"
        with self.assertRaises(RuleError):review_packet(self.prose,s,r,"authorized_continuation",m,"retornar")
    def test_no_automatic_choice(self):
        s,r,m=self.packet();m["selected"]="a"
        with self.assertRaises(RuleError):review_packet(self.prose,s,r,"authorized_continuation",m,"retornar")
    def test_material_stop_requires_options(self):
        s,r,m=self.packet()
        with self.assertRaises(RuleError):review_packet(self.prose,s,r,"material_choice",m,"retornar")
    def test_protected_power_flag(self):
        p="CREATION entrou em cooldown e não podia ser usado."
        s,r,m=self.packet();s[0]["end"]=len(p)
        with self.assertRaises(RuleError):review_packet(p,s,r,"authorized_continuation",m,"retornar")
    def test_comparison_is_not_quality_grade(self):
        a=self.prose;b=a+"\nA chuva caiu."
        r={"task_sha256":"a"*64,"source_sha256":"b"*64,"reviewer":"not_assigned","blind":False,"preference":"unreviewed","evidence":[]}
        p=paired_protocol("case1",a,b,r);self.assertFalse(p["certified"]);self.assertFalse(p["independence_verified"])
    def test_preference_needs_evidence(self):
        r={"task_sha256":"a"*64,"source_sha256":"b"*64,"reviewer":"reviewer","blind":True,"preference":"candidate","evidence":[]}
        with self.assertRaises(RuleError):paired_protocol("case1",self.prose,self.prose+" Mais.",r)
    def test_empty_prose_rejected(self):
        with self.assertRaises(RuleError):diagnostics("# Título")
