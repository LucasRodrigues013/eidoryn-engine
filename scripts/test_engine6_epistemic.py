import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages
from eidoryn.engine6_structural import StructuralView
from eidoryn.engine6_epistemic import EpistemicView,classify,BLOCKED
from eidoryn.core import RuleError

def example():
    texts=["## Cena","Ano 843 · 17 de Brotar · 07:20 · Primavera","O viajante decidiu sair.","Ela respondeu:","— Talvez eu vá — disse Ana.","segredo invisível","— Ouvira falar de um rumor.","## Próximos caminhos","1. Explorar a torre.","Ação livre: decidir.","## Capítulo seguinte","A porta abriu.","*Trecho novo após a abertura*","A chuva caiu.","futuro invisível"]
    raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
    for j,s in enumerate(texts):
        rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("other",) if j==5 else ("director",),(),10 if j==14 else 0));i+=len(s)+2
    src={"p":raw};return EvidenceIndex(rs,src),src,rs
class EpistemicTests(unittest.TestCase):
    def setUp(self):
        self.x,self.s,self.rs=example();self.v=EpistemicView(self.x,self.s,"director",0)
    def test_menu_reset(self):
        for i in (7,8,9):self.assertIn("unexecuted_option",self.v.tags[self.rs[i].id].labels)
        self.assertNotIn("unexecuted_option",self.v.tags[self.rs[11].id].labels)
    def test_editorial_excluded(self):
        self.assertIn("editorial",self.v.tags[self.rs[12].id].labels)
        self.assertNotIn(self.rs[12],self.v.clean.visible("director",0))
    def test_modal_speech(self):
        x=classify(self.rs[4]);self.assertIn("speech",x.labels);self.assertIn("possibility_cue",x.labels);self.assertEqual(x.speaker,"Ana")
    def test_unknown_attribution(self):
        self.assertIsNone(classify(self.rs[6]).speaker);self.assertIn("hearsay_cue",classify(self.rs[6]).labels)
    def test_link_literal(self):
        r=self.v.linked(self.rs[3]);self.assertEqual(r.text,self.s["p"][r.start:r.end]);self.assertIn(self.rs[4].text,r.text);self.assertNotIn("invisível",r.text)
    def test_boundaries(self):
        for i in (1,10,11,13):self.assertEqual(self.v.linked(self.rs[i]),self.rs[i])
    def test_adjacent_speech(self):
        self.assertEqual(self.v.speech_links(self.rs[4]),((self.rs[3].id,self.rs[4].id,"adjacent_reporting_context"),))
    def test_scope(self):
        other=StructuralView(self.x,passages(self.x,self.s,"director",10),self.s,"director",10)
        with self.assertRaises(RuleError):self.v.retrieve("porta","linked",other)
    def test_retrieval(self):
        st=StructuralView(self.x,passages(self.x,self.s,"director",0),self.s,"director",0)
        for m in ("filtered","linked","linked_compact","linked_lines"):
            p=self.v.retrieve("porta decidir rumor torre",""+m,st,10,1000)
            self.assertLessEqual(p["used_characters"],1000)
            self.assertTrue(all(self.v.safe(r) and r.kind=="draft" and r.text==self.s["p"][r.start:r.end] for r in p["records"]))
if __name__=="__main__":unittest.main()
