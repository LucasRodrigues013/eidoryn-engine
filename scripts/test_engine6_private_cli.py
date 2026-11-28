"""Actual subprocess CLI on synthetic data only. No reserved inputs."""
import unittest,json,tempfile,os,subprocess,sys,stat
from pathlib import Path
from copy import deepcopy
from test_engine6_private_review_runner import fixture,H
from engine6_private_review_runner import sha,PIN,bind_judgments
from engine6_qualification_instruments import POLICY,HEAD
ROOT=Path(__file__).resolve().parents[1]
class CLITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory();cls.base=Path(cls.t.name)
        cls.copy=cls.base/"checkout"
        subprocess.run(["git","clone","--shared","--no-checkout",str(ROOT),str(cls.copy)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(["git","-C",str(cls.copy),"sparse-checkout","set","src"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(["git","-C",str(cls.copy),"checkout","--detach",PIN],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    @classmethod
    def tearDownClass(cls):cls.t.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=self.base);self.d=Path(self.tmp.name);self.p,self.raw=fixture()
        self.cases=self.d/"cases.json";self.corpus=self.d/"corpus.json";self.out=self.d/"out.json";self.write(self.cases,json.dumps(self.p).encode());self.write(self.corpus,self.raw)
    def tearDown(self):self.tmp.cleanup()
    def write(self,path,raw):
        path.write_bytes(raw);path.chmod(0o600)
    def call(self,script,args,root=None,import_root=None):
        root=root or self.copy;env=dict(os.environ,PYTHONPATH=str((import_root or root)/"src")+os.pathsep+str(ROOT/"scripts"),PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable,"-B",str(ROOT/"scripts"/script),"--root",str(root),*args],env=env,cwd=self.d,capture_output=True,text=True)
    def run_cli(self,extra=None,root=None):
        args=["--cases",str(self.cases),"--cases-sha",sha(self.cases.read_bytes()),"--corpus",str(self.corpus),"--output",str(self.out)]
        if extra:args+=extra
        return self.call("engine6_private_review_runner.py",args,root)
    def refuse(self,r):
        self.assertNotEqual(r.returncode,0);self.assertFalse(self.out.exists())
        for token in ("segredo exclusivo","registro público","Traceback"):self.assertNotIn(token,r.stdout+r.stderr)
    def test_actual_cli_and_binding(self):
        r=self.run_cli();self.assertEqual(r.returncode,0,r.stderr);meta=json.loads(r.stdout)
        self.assertEqual(set(meta),{"status","sha256","count","certified"});self.assertEqual(meta["sha256"],sha(self.out.read_bytes()));self.assertEqual(stat.S_IMODE(self.out.stat().st_mode),0o600)
        x=json.loads(self.out.read_bytes());self.assertEqual(x["case_package_sha256"],sha(self.cases.read_bytes()));self.assertEqual(x["corpus_sha256"],sha(self.raw))
        j=deepcopy(x["results"])
        for c in j:
            c["negative_verdict"]=None
            for z in c["records"]:z["relevant"]=True;z["judgment_sha256"]=H
        self.assertEqual(bind_judgments(self.p,x["results"],j)["recall_micro"],1)
        self.assertNotIn("segredo exclusivo",self.out.read_text());self.assertNotIn("futuro exclusivo",self.out.read_text())
        old=self.out.read_bytes();self.assertNotEqual(self.run_cli().returncode,0);self.assertEqual(old,self.out.read_bytes())
    def test_wrong_package_hash(self):self.refuse(self.run_cli(["--cases-sha","0"*64]))
    def test_tampered_corpus(self):
        self.write(self.corpus,self.raw+b" ");self.refuse(self.run_cli())
    def test_missing_import(self):self.refuse(self.run_cli(root=self.d))
    def test_wrong_root(self):
        self.refuse(self.call("engine6_private_review_runner.py",["--cases",str(self.cases),"--cases-sha",sha(self.cases.read_bytes()),"--corpus",str(self.corpus),"--output",str(self.out)],root=self.d,import_root=self.copy))
    def test_private_path_inside_checkout(self):
        p=self.copy/"inside.json";self.write(p,self.cases.read_bytes())
        try:self.refuse(self.run_cli(["--cases",str(p)]))
        finally:p.unlink()
    def test_open_permissions(self):
        self.cases.chmod(0o644);self.refuse(self.run_cli());self.cases.chmod(0o600);self.d.chmod(0o755)
        try:self.refuse(self.run_cli())
        finally:self.d.chmod(0o700)
    def test_symlink_input_and_output(self):
        link=self.d/"link";link.symlink_to(self.cases);self.refuse(self.run_cli(["--cases",str(link)]));link.unlink()
        link.symlink_to(self.d/"missing");self.refuse(self.run_cli(["--output",str(link)]));self.assertFalse((self.d/"missing").exists())
    def test_checkout_byte_tamper(self):
        p=self.copy/"src/eidoryn/engine6.py";raw=p.read_bytes()
        try:
            subprocess.run(["git","-C",str(self.copy),"update-index","--assume-unchanged","src/eidoryn/engine6.py"],check=True)
            p.write_bytes(raw+b"\n# synthetic byte alteration\n");self.refuse(self.run_cli())
        finally:
            p.write_bytes(raw);subprocess.run(["git","-C",str(self.copy),"update-index","--no-assume-unchanged","src/eidoryn/engine6.py"],check=True)
    def test_extra_source(self):
        p=self.copy/"src/eidoryn/synthetic_extra.py";p.write_text("# extra")
        try:self.refuse(self.run_cli())
        finally:p.unlink()
    def aggregate(self,mutate=None,authorized=True,digest=None):
        a=dict(schema="eidoryn/qualification-aggregate/1.0",implementation_commit=PIN,head_sha256=HEAD,policy=POLICY,package_sha256=None,population_sha256=None,review_attestation_sha256=None,independent_review_attested=False,metrics={},critical_regressions=None,unauthorized_promotions=None)
        if mutate:mutate(a)
        p=self.d/"aggregate.json";raw=json.dumps(a).encode();self.write(p,raw)
        return self.call("engine6_aggregate_export.py",["--input",str(p),"--sha",digest or sha(raw),"--output",str(self.out)]+(["--authorize-export"] if authorized else []))
    def test_aggregate_export(self):
        r=self.aggregate();self.assertEqual(r.returncode,0,r.stderr);a=json.loads(self.out.read_bytes());self.assertFalse(a["published"]);self.assertFalse(a["screening"]["certified"]);self.assertEqual(a["screening"]["status"],"HOLD");self.assertEqual(len(a["screening"]["metrics"]),10)
        self.assertEqual(json.loads(r.stdout)["sha256"],sha(self.out.read_bytes()))
    def test_aggregate_refusals(self):
        for r in (self.aggregate(authorized=False),self.aggregate(digest="0"*64),self.aggregate(lambda a:a.update(questions=["segredo exclusivo"])),self.aggregate(lambda a:a["metrics"].update(retrieval_recall={"numerator":36,"denominator":36,"evidence":[H],"population":H}))):self.refuse(r)
if __name__=="__main__":unittest.main()
