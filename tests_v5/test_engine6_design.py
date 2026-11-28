import unittest
from eidoryn.core import RuleError
from eidoryn.engine6 import text_hash
from eidoryn.engine6_design import tokenize,model,render,contrast_report,contrast

class DesignTests(unittest.TestCase):
    prose="# Capítulo 1 — Chegada\n\n17 de Brotar de 843 · Primavera · Dia 1\n\n— Olá, viajante.\n***\nA chuva caiu.\n"
    def make(self,prose=None,menu=None,panel=None,receipt=None):
        p=self.prose if prose is None else prose
        a={"fictional_date":"17 de Brotar de 843","local_time":"07:20","location":"Ponte","day":1}
        if menu is None:menu={"status":"PROPOSTA_NAO_SELECIONADA","selected":None,"free_action":True,"basis_sha256":text_hash(p),
            "options":[{"id":"o"+str(i),"intent":"Rota "+str(i),"gain":"Ganho "+str(i),"risk":"Risco "+str(i),"consequence":"Efeito "+str(i)} for i in range(4)]}
        return model("cap001","Chegada",p,text_hash(p),a,a,menu,panel,receipt)
    def test_literal_roundtrip(self):
        self.assertEqual("".join(t["raw"] for t in tokenize(self.prose)),self.prose)
    def test_crlf_roundtrip(self):
        p=self.prose.replace("\n","\r\n");self.assertEqual("".join(t["raw"] for t in tokenize(p)),p)
    def test_semantic_layout(self):
        html=render(self.make());self.assertIn('lang="pt-BR"',html);self.assertEqual(html.count("<h1"),1)
        self.assertIn('aria-label="Abertura"',html);self.assertIn('aria-label="Encerramento"',html);self.assertIn("— Olá, viajante.",html)
    def test_equal_choices(self):
        html=render(self.make());self.assertEqual(html.count('<li class="choice">'),4)
        self.assertIn("Ação livre",html);self.assertNotIn("<button",html)
    def test_escape_untrusted_text(self):
        html=render(self.make(prose="<script>alert(1)</script>"))
        self.assertNotIn("<script>",html);self.assertIn("&lt;script&gt;",html)
    def test_contrast(self):
        self.assertTrue(all(x>=4.5 for x in contrast_report().values()))
        self.assertAlmostEqual(contrast("#FFFFFF","#000000"),21)
    def test_source_hash(self):
        m=self.make();a={"fictional_date":"17 de Brotar de 843","local_time":None,"location":"Ponte"}
        with self.assertRaises(RuleError):model("cap001","Chegada",self.prose,"0"*64,a,a,{"options":[]})
    def test_bad_menu_selection(self):
        m={"selected":"o1","free_action":True,"basis_sha256":text_hash(self.prose),"options":[]}
        with self.assertRaises(RuleError):self.make(menu=m)
    def test_legacy_three_choices_rejected(self):
        m={"selected":None,"free_action":True,"basis_sha256":text_hash(self.prose),"options":[{"id":str(i),"intent":str(i),"consequence":str(i)} for i in range(3)]}
        with self.assertRaises(RuleError):self.make(menu=m)
    def test_explicit_panels_only(self):
        panel={"inventory":["Espada"],"characters":[{"name":"Viajante","description":"Mercadora"}],"state":"Descansado"}
        html=render(self.make(panel=panel));self.assertIn("Espada",html);self.assertIn("Mercadora",html)
        panel["director"]={"secret":"hidden"}
        with self.assertRaises(RuleError):self.make(panel=panel)
    def test_no_fake_save(self):
        html=render(self.make());self.assertIn("nenhum salvamento declarado",html)
    def test_verified_receipt(self):
        r={"chapter":"cap001","status":"VALIDATED_FOR_GIT_COMMIT","head_sha256":"a"*64,"canon_advanced":False}
        self.assertIn("Recibo verificado no checkout",render(self.make(receipt=r)))
    def test_unknown_time(self):
        a={"fictional_date":"17 de Brotar de 843","local_time":None,"location":"Ponte"}
        m={"selected":None,"free_action":True,"basis_sha256":text_hash(self.prose),"options":[],"status":"CONTINUATION_AUTHORIZED","authorization_literal":"continuar"}
        self.assertIn("Horário não identificado",render(model("cap001","Chegada",self.prose,text_hash(self.prose),a,a,m)))
    def test_responsive_accessibility_markers(self):
        html=render(self.make());self.assertIn("@media(max-width:42rem)",html);self.assertIn(":focus-visible",html);self.assertIn("prefers-reduced-motion",html)
