"""Development-only vector and Portuguese stemming comparison. No runtime integration."""
from collections import Counter,defaultdict
from functools import lru_cache
from math import log
import re,unicodedata
import numpy as np
from nltk.stem import SnowballStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from .core import require,nonempty
from .engine6 import EvidenceIndex,tokens
from .engine6_indexed import STOP,ScopedBM25,pack

_stemmer=SnowballStemmer("portuguese")
@lru_cache(maxsize=16384)
def stem(w):
    return _stemmer.stem(w)

def snow_terms(text):
    out=[]
    for w in re.findall(r"[^\W_]+",unicodedata.normalize("NFC",text.casefold())):
        flat=tokens(w)[0]
        if flat in STOP:continue
        # Negation and quantities must remain available. Preserve exact literal evidence.
        out.append(flat if not w.isalpha() or flat in ("nao","nunca","jamais","nem","sem") else stem(w))
    return out

class SnowBM25:
    def __init__(self,index,audience,at,kinds=None,entities=()):
        require(isinstance(index,EvidenceIndex),"Verified index required")
        self.rows=index.visible(audience,at,kinds,entities)
        self.postings=defaultdict(list);lengths=[]
        for i,r in enumerate(self.rows):
            c=Counter(snow_terms(r.text));lengths.append(sum(c.values()))
            for w,tf in c.items():self.postings[w].append((i,tf))
        n=len(self.rows);avg=sum(lengths)/max(n,1)
        self.norm=[1.2*(.25+.75*l/max(avg,1)) for l in lengths]
        self.idf={w:log(1+(n-len(p)+.5)/(len(p)+.5)) for w,p in self.postings.items()}
    def ranked(self,query,limit=10):
        require(type(limit) is int and 1<=limit<=100,"Invalid limit")
        scores=defaultdict(float)
        for w in sorted(set(snow_terms(nonempty(query)))):
            for i,tf in self.postings.get(w,()):
                scores[i]+=self.idf[w]*tf*2.2/(tf+self.norm[i])
        return tuple(self.rows[i] for i in sorted(scores,key=lambda i:(-scores[i],-self.rows[i].minute,self.rows[i].id))[:limit])
class VectorIndex:
    """Fit only on visible literal evidence; no queries or labels are training inputs."""
    def __init__(self,index,audience,at,mode,kinds=None,entities=()):
        require(isinstance(index,EvidenceIndex),"Verified index required")
        require(mode in ("word","char","lsa"),"Invalid vector mode")
        self.rows=index.visible(audience,at,kinds,entities)
        self.mode=mode;self.vec=None;self.svd=None;self.matrix=None
        if not self.rows:return
        self.vec=(TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),strip_accents="unicode",min_df=2,dtype=np.float32)
                  if mode=="char" else TfidfVectorizer(analyzer=snow_terms,min_df=1,dtype=np.float32))
        try:x=self.vec.fit_transform([r.text for r in self.rows])
        except ValueError as e:
            if "empty vocabulary" in str(e) or "After pruning" in str(e):self.vec=None;return
            raise
        if mode=="lsa" and min(x.shape)>2:
            self.svd=TruncatedSVD(n_components=min(64,min(x.shape)-1),n_iter=7,random_state=42)
            self.matrix=normalize(self.svd.fit_transform(x))
        else:self.matrix=x
    def ranked(self,query,limit=10):
        require(type(limit) is int and 1<=limit<=100,"Invalid limit")
        nonempty(query)
        if self.vec is None:return ()
        q=self.vec.transform([query])
        if q.nnz==0:return ()
        if self.svd is not None:
            scores=self.matrix@normalize(self.svd.transform(q))[0]
        else:scores=(self.matrix@q.T).toarray().ravel()
        # Rounded score gives stable ties across tiny floating-point differences.
        ix=sorted((i for i,s in enumerate(scores) if s>0),key=lambda i:(-round(float(scores[i]),8),-self.rows[i].minute,self.rows[i].id))
        return tuple(self.rows[i] for i in ix[:limit])
    def matrix_bytes(self):
        if self.matrix is None:return 0
        x=self.matrix
        n=x.nbytes if isinstance(x,np.ndarray) else x.data.nbytes+x.indices.nbytes+x.indptr.nbytes
        if self.svd is not None:n+=self.svd.components_.nbytes
        return int(n)
def rrf(rankings,limit):
    scores=defaultdict(float);rows={}
    for seq in rankings:
        for i,r in enumerate(seq,1):
            if r.id in rows:require(rows[r.id]==r,"Conflicting evidence id")
            rows[r.id]=r;scores[r.id]+=1/(60+i)
    return tuple(rows[k] for k in sorted(scores,key=lambda k:(-scores[k],-rows[k].minute,k))[:limit])
class AdvancedView:
    """All candidate methods share the very same verified visibility scope."""
    def __init__(self,index,audience,at,kinds=None,entities=()):
        self.index=index;self.audience=audience;self.at=at;self.kinds=kinds;self.entities=tuple(entities)
        self.rows=index.visible(audience,at,kinds,entities)
    def build(self,mode):
        if mode=="prefix":return ScopedBM25(self.index,self.audience,self.at,self.kinds,self.entities,mode="morph")
        if mode=="snow":return SnowBM25(self.index,self.audience,self.at,self.kinds,self.entities)
        return VectorIndex(self.index,self.audience,self.at,mode,self.kinds,self.entities)
    def retrieve(self,models,query,mode,limit=10,budget=3000):
        require(mode in ("prefix","snow","word","char","lsa","rrf","interleave"),"Invalid mode")
        keys=("prefix","snow","char","lsa") if mode=="rrf" else ("prefix","lsa") if mode=="interleave" else (mode,)
        for k in keys:require(models[k].rows==self.rows,"Mixed view")
        seq=[models[k].ranked(query,limit) for k in keys]
        if mode=="rrf":rows=rrf(seq,limit*len(keys))
        elif mode=="interleave":rows=tuple(s[i] for i in range(max(map(len,seq))) for s in seq if i<len(s))
        else:rows=seq[0]
        return pack(rows,limit,budget)
