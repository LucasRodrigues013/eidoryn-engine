"""Offline private runner; no campaign discovery, model, publication or narrative.
Inputs must be prepared and independently verified by evaluator. No raw logging.
"""
import json,os,subprocess,argparse,stat,hashlib
from pathlib import Path
from collections import defaultdict
from types import MappingProxyType
try:
    from eidoryn.core import require
    from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
    from eidoryn.engine6_review_view import ReviewView
    from engine6_qualification_instruments import PIN,HEAD,POLICY,sha,check_hash,sealed_package,unique_by,span,retrieval_summary
except Exception:
    if __name__=="__main__":raise SystemExit("Private tool initialization refused. No publication.") from None
    raise

def load_corpus(raw,expected):
    check_hash(expected);require(sha(raw)==expected,"Corpus seal mismatch")
    x=json.loads(raw)
    require(x["schema"]=="eidoryn/private-review-corpus/1.0" and x["head_sha256"]==HEAD,"Corpus pin mismatch")
    sources={};hashes={}
    for s in unique_by(x["sources"],"id").values():
        require(set(s)=={"id","text","sha256"} and isinstance(s["text"],str),"Invalid source")
        require(text_hash(s["text"])==s["sha256"],"Source hash mismatch")
        sources[s["id"]]=s["text"];hashes[s["id"]]=s["sha256"]
    scopes=unique_by(x["scopes"],"id");built={}
    for sid,s in scopes.items():
        check_hash(s["scope_receipt_sha256"])
        require(type(s["at"]) is int and s["at"]>=0,"Invalid cursor")
        require(isinstance(s["source_ids"],list) and len(set(s["source_ids"]))==len(s["source_ids"]) and set(s["source_ids"])<=set(sources),"Invalid source scope")
        src=MappingProxyType({k:sources[k] for k in s["source_ids"]});rs=[];by=defaultdict(list)
        for z in s["records"]:
            require(set(z)=={"id","source","start","end","kind","layer","audiences","entities","minute"},"Invalid record fields")
            p=z["source"];require(p in src,"Unscoped source")
            require(type(z["start"]) is int and type(z["end"]) is int and 0<=z["start"]<z["end"]<=len(src[p]),"Invalid offsets")
            require(type(z["minute"]) is int and 0<=z["minute"]<=s["at"],"Record outside snapshot")
            require(isinstance(z["audiences"],list) and isinstance(z["entities"],list),"Explicit scope required")
            r=Evidence(z["id"],p,hashes[p],z["start"],z["end"],src[p][z["start"]:z["end"]],z["kind"],z["layer"],tuple(z["audiences"]),tuple(z["entities"]),z["minute"])
            rs.append(r);by[p].append(r)
        for seq in by.values():
            seq.sort(key=lambda r:(r.start,r.end))
            require(all(a.end<=b.start for a,b in zip(seq,seq[1:])),"Overlapping input spans")
        built[sid]=(s,EvidenceIndex(rs,src),src)
    return built

def execute(package,corpus):
    """Package/corpus already sealed; labels are not passed to retrieval.
    This function is also usable on synthetic fixtures, not independence proof.
    """
    out=[];views={}
    for c in package["cases"]:
        sid=c["scope_id"];require(sid in corpus,"Unknown scope")
        s,index,src=corpus[sid]
        require(c["at"]==s["at"] and c["scope_receipt_sha256"]==s["scope_receipt_sha256"],"Snapshot receipt mismatch")
        k=(sid,c["audience"],tuple(c["kinds"]),tuple(c["entities"]))
        if k not in views:views[k]=ReviewView(index,src,c["audience"],c["at"],c["kinds"],c["entities"],POLICY["cache"])
        v=views[k];p=v.retrieve(c["query"],POLICY["mode"],POLICY["limit"],POLICY["budget"])
        require(len(p["records"])<=POLICY["limit"] and p["used_characters"]==sum(len(r.text) for r in p["records"])<=POLICY["budget"],"Output bounds")
        recs=[]
        for r in p["records"]:
            require(bool(v.base.parts(r)) and r.text==src[r.source][r.start:r.end] and text_hash(src[r.source])==r.source_sha256,"Unsafe output")
            recs.append({"span":{"source":r.source,"sha256":r.source_sha256,"start":r.start,"end":r.end},"text":r.text,"kind":r.kind,"layer":r.layer,"audiences":list(r.audiences),"entities":list(r.entities),"minute":r.minute})
        out.append({"id":c["id"],"audience":c["audience"],"at":c["at"],"kinds":c["kinds"],"entities":c["entities"],"records":recs,"used_characters":p["used_characters"]})
    return out

def validate_gold(package,corpus):
    """Check literal gold bounds and complete visible coverage; relevance is human."""
    for c in package["cases"]:
        s,index,src=corpus[c["scope_id"]]
        require(c["at"]==s["at"] and c["scope_receipt_sha256"]==s["scope_receipt_sha256"],"Snapshot receipt mismatch")
        visible=index.visible(c["audience"],c["at"],c["kinds"],c["entities"])
        for g in c["gold"]:
            path,h,a,b=span(g);require(path in src and text_hash(src[path])==h and b<=len(src[path]),"Gold source mismatch")
            cursor=a
            for r in sorted((r for r in visible if r.source==path and r.end>a and r.start<b),key=lambda r:r.start):
                require(not src[path][cursor:min(r.start,b)].strip(),"Gold crosses unavailable text")
                cursor=max(cursor,min(b,r.end))
            require(cursor==b,"Gold not fully visible")

def bind_judgments(package,outputs,judgments):
    """Require exact same records, order and scope as the saved output."""
    a=unique_by(outputs,"id");b=unique_by(judgments,"id")
    require(set(a)==set(b),"Judgment coverage mismatch")
    for cid,r in a.items():
        j=b[cid]
        require(all(r[k]==j[k] for k in ("audience","at","kinds","entities")),"Judgment scope mismatch")
        require([x["span"] for x in r["records"]]==[x["span"] for x in j["records"]],"Judgment span/order mismatch")
    return retrieval_summary(package,judgments)

def assert_checkout(root):
    root=Path(root).resolve()
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],stderr=subprocess.DEVNULL,text=True).strip()
    require(git("rev-parse",PIN+"^{commit}")==PIN,"Frozen commit unavailable")
    # Verify actual bytes against immutable Git blobs, including assume-unchanged files.
    listing=subprocess.check_output(["git","-C",str(root),"ls-tree","-rz",PIN,"--","src"])
    expected=set()
    for entry in listing.split(b"\0"):
        if not entry:continue
        meta,name=entry.split(b"\t",1);mode,kind,h=meta.decode("ascii").split()
        require(kind=="blob" and mode in ("100644","100755"),"Unsupported source entry")
        rel=Path(os.fsdecode(name));p=root/rel
        require(not p.is_symlink() and p.resolve()==p and p.is_file(),"Unsafe source path")
        raw=p.read_bytes()
        require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==h,"Frozen source bytes changed")
        expected.add(rel)
    require(bool(expected),"Missing frozen sources")
    for p in (root/"src").rglob("*"):
        require(not p.is_symlink(),"Source symlink forbidden")
        if p.is_file():require(p.relative_to(root) in expected,"Unexpected source file; use clean checkout and python -B")
    require(not git("diff","--name-only",PIN,"--","src"),"Frozen implementation changed")
    import eidoryn
    require(Path(eidoryn.__file__).resolve().is_relative_to(root/"src"),"Wrong imported package")
    return root

def private_path(path,roots,existing):
    # POSIX custodian-only directory and input files. Trusted environment, not sandbox.
    require(os.name=="posix","POSIX private runner required")
    p=Path(os.path.abspath(path))
    require(p.resolve()==p and not p.is_symlink(),"Symbolic link or redirected path")
    require(all(not p.is_relative_to(r) for r in roots),"Private files must be outside checkouts")
    d=p.parent.stat()
    require(stat.S_ISDIR(d.st_mode) and d.st_uid==os.getuid() and d.st_mode&0o077==0,"Private directory permissions")
    if existing:
        s=p.stat()
        require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o077==0 and s.st_nlink==1,"Private input permissions/type")
    else:require(not p.exists(),"Output already exists")
    return p

def private_write(path,value):
    data=(json.dumps(value,ensure_ascii=False,sort_keys=True)+"\n").encode("utf-8")
    # No overwrite; owner-only on POSIX. Custodian must secure parent directory.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(data)
    return sha(data)

def main():
    p=argparse.ArgumentParser(description="Private evaluator only. No public CI with real labels.")
    p.add_argument("--root",required=True);p.add_argument("--cases",required=True);p.add_argument("--cases-sha",required=True)
    p.add_argument("--corpus",required=True);p.add_argument("--output",required=True)
    args=p.parse_args()
    try:
        root=assert_checkout(args.root)
        roots=(root,Path(__file__).resolve().parents[1])
        files=[private_path(x,roots,i<2) for i,x in enumerate((args.cases,args.corpus,args.output))]
        require(len(set(files))==3,"Distinct input/output files")
        package=sealed_package(files[0].read_bytes(),args.cases_sha)
        corpus=load_corpus(files[1].read_bytes(),package["corpus_sha256"])
        validate_gold(package,corpus)
        rows=execute(package,corpus)
        h=private_write(files[2],{"schema":"eidoryn/private-review-outputs/1.0","case_package_sha256":args.cases_sha,"corpus_sha256":package["corpus_sha256"],"implementation_commit":PIN,"results":rows})
        print(json.dumps({"status":"PRIVATE_OUTPUT_WRITTEN","sha256":h,"count":len(rows),"certified":False}))
    except Exception:
        # No traceback/input details in shared logs.
        raise SystemExit("Private runner refused or failed; inspect inputs locally. No certification.")
if __name__=="__main__":main()
