"""Offline command line. No remote authentication or story-generation service."""
import argparse,json,sys
from pathlib import Path
from .core import RuleError
from .ledger import Ledger
from .legacy import recover

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main(argv=None):
    p=argparse.ArgumentParser(prog='eidoryn');sub=p.add_subparsers(dest='command',required=True)
    x=sub.add_parser('resume-drive');x.add_argument('folder');x.add_argument('--literal',action='store_true')
    x=sub.add_parser('recover-legacy');x.add_argument('root');x.add_argument('--summary',action='store_true')
    for name,args in {'init-synthetic':['db','seed'],'intent':['db','file'],'archive':['db','file'],'promote':['db','draft','choice','review'],'head':['db'],'audit':['db'],'resume':['db'],'backup':['db','destination'],'plan-world':['db','target'],'direct':['db','file'],'dispose':['db','draft','classification','source','reason']}.items():
        x=sub.add_parser(name)
        for a in args:x.add_argument(a)
        if name=='resume':x.add_argument('--director',action='store_true');x.add_argument('--query')
    a=p.parse_args(argv)
    try:
        if a.command=='resume-drive':
            from .operational import recover_drive
            result=recover_drive(a.folder,include_literal=a.literal)
        elif a.command=='recover-legacy':
            result=recover(a.root)
            if a.summary:result={k:result[k] for k in ('schema','official_campaign_locked','manifest_verified','entity_count','drafts','not_promoted','external_persistence')}|{'revision':result['head']['revision'],'last_committed':result['head']['last_committed_chapter']}
        else:
            l=Ledger(a.db)
            if a.command=='init-synthetic':result=Ledger.create(a.db,read(a.seed)).head()
            elif a.command=='intent':l.record_initial_intent(read(a.file));result={'status':'INTENCAO_LOCAL_REGISTRADA','head':l.head()}
            elif a.command=='archive':
                d=read(a.file);d['choice_policy']='four-balanced-v1';result=l.archive(d)
            elif a.command=='promote':result=l.promote(a.draft,read(a.choice),read(a.review))
            elif a.command=='head':result=l.head()
            elif a.command=='audit':result=l.audit()
            elif a.command=='resume':result=l.resume(director=a.director,query=a.query)
            elif a.command=='backup':result=l.backup(a.destination)
            elif a.command=='plan-world':result=l.plan_world(int(a.target))
            elif a.command=='direct':result=l.direct(**read(a.file))
            elif a.command=='dispose':l.dispose(a.draft,a.classification,a.source,a.reason);result={'status':a.classification,'head':l.head()}
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (ValueError,RuleError,OSError,KeyError) as e:print(f'BLOQUEADO: {e}',file=sys.stderr);return 1
