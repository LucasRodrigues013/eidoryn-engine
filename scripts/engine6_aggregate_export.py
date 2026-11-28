"""Review-only aggregate export, no publication or independence certification."""
import argparse,json
from pathlib import Path
try:
    from eidoryn.core import require
    from engine6_qualification_instruments import sha,check_hash,screen_aggregate
    from engine6_private_review_runner import assert_checkout,private_path,private_write
except Exception:
    if __name__=="__main__":raise SystemExit("Private tool initialization refused. No publication.") from None
    raise

def export(raw,expected):
    check_hash(expected);require(sha(raw)==expected,"Aggregate seal mismatch")
    a=json.loads(raw)
    # screen_aggregate validates exact key set, hashes and bounded numeric types.
    gate=screen_aggregate(a)
    # Reconstruct approved schema only, never include caller extras or raw case data.
    keys=("schema","implementation_commit","head_sha256","policy","package_sha256","population_sha256","review_attestation_sha256","independent_review_attested","metrics","critical_regressions","unauthorized_promotions")
    return {"schema":"eidoryn/review-aggregate-export/1.0","aggregate":{k:a[k] for k in keys},"screening":gate["screening"],"independence_verified_by_tool":False,"human_review_required":True,"published":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--input",required=True);p.add_argument("--sha",required=True);p.add_argument("--output",required=True);p.add_argument("--authorize-export",action="store_true");a=p.parse_args()
    try:
        require(a.authorize_export,"Export requires explicit authorization")
        root=assert_checkout(a.root);roots=(root,Path(__file__).resolve().parents[1])
        i=private_path(a.input,roots,True);o=private_path(a.output,roots,False)
        result=export(i.read_bytes(),a.sha);h=private_write(o,result)
        print(json.dumps({"status":"AGGREGATE_WRITTEN_FOR_HUMAN_REVIEW","sha256":h,"published":False,"certified":False}))
    except Exception:raise SystemExit("Aggregate export refused or failed. No publication.")
if __name__=="__main__":main()
