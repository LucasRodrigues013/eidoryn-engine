"""Engine 6 candidate: read-only evidence retrieval and measurable qualification.

No campaign writes, model calls, training, canon promotion or implicit authority.
Input documents must be explicitly classified by the trusted operator.
"""
from dataclasses import dataclass
from collections import Counter
from hashlib import sha256
import re
import unicodedata
from .core import require, ident, nonempty, digest
from .excellence import narrative_lines, narrative_words

KINDS = frozenset(("canonical", "draft", "rumor", "author_policy", "unknown"))
LAYERS = frozenset(("immediate", "episodic", "semantic", "relational", "authorial"))
METRICS = {"critical_integrity": 1.0, "fact_accuracy": .99,
           "identity_accuracy": .99, "time_accuracy": .99,
           "retrieval_recall": .95, "evidence_accuracy": .98,
           "author_agreement": .90, "blind_preference": .65,
           "recurrence_reduction": .80, "latency_reduction": .25}
PARTITIONS = ("development", "validation", "reserved")

def tokens(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return re.findall(r"[^\W_]+", "".join(c for c in normalized if not unicodedata.combining(c)))

def text_hash(text):
    return sha256(text.encode("utf-8")).hexdigest()

@dataclass(frozen=True)
class Evidence:
    id: str
    source: str
    source_sha256: str
    start: int
    end: int
    text: str
    kind: str
    layer: str
    audiences: tuple
    entities: tuple = ()
    minute: int = 0

    def __post_init__(self):
        ident(self.id)
        nonempty(self.source)
        nonempty(self.text)
        require(re.fullmatch(r"[0-9a-f]{64}", self.source_sha256) is not None, "Invalid source digest")
        require(type(self.start) is int and type(self.end) is int and 0 <= self.start < self.end, "Invalid span")
        require(self.end-self.start == len(self.text), "Span length mismatch")
        require(self.kind in KINDS and self.layer in LAYERS, "Unclassified evidence")
        require(type(self.audiences) is tuple and self.audiences and len(set(self.audiences)) == len(self.audiences), "Explicit audiences required")
        require(type(self.entities) is tuple, "Invalid entities")
        for a in self.audiences + self.entities:
            ident(a)
        require(type(self.minute) is int and self.minute >= 0, "Invalid fictional time")

class EvidenceIndex:
    """Ephemeral index, not a second ledger. Exact Unicode offsets, no inference."""
    def __init__(self, records, sources):
        self._records = tuple(records)
        ids = set()
        hashes = {}
        for r in self._records:
            require(isinstance(r, Evidence) and r.id not in ids, "Duplicate or invalid evidence")
            ids.add(r.id)
            require(r.source in sources and isinstance(sources[r.source], str), "Missing source")
            raw = sources[r.source]
            if r.source not in hashes:
                hashes[r.source] = text_hash(raw)
            require(hashes[r.source] == r.source_sha256 and raw[r.start:r.end] == r.text, "Evidence mismatch")

    def visible(self, audience, at, kinds=None, entities=()):
        ident(audience)
        require(type(at) is int and at >= 0, "Invalid retrieval time")
        allowed = KINDS if kinds is None else frozenset(kinds)
        require(allowed <= KINDS, "Invalid classification filter")
        require(isinstance(entities, (tuple, list)), "Invalid entity filter")
        requested = set(entities)
        for e in requested:
            ident(e)
        return tuple(r for r in self._records if audience in r.audiences and r.minute <= at and r.kind in allowed and requested <= set(r.entities))

    def search(self, query, audience, at, limit=10, kinds=None, entities=()):
        require(type(limit) is int and 1 <= limit <= 100, "Invalid retrieval bounds")
        q = set(tokens(nonempty(query)))
        require(bool(q), "Empty query tokens")
        ranked = []
        for r in self.visible(audience, at, kinds, entities):
            terms = set(tokens(r.text))
            overlap = len(q & terms)
            if overlap:
                ranked.append((overlap / len(q), r))
        ranked.sort(key=lambda x: (-x[0], -x[1].minute, x[1].id))
        return tuple(r for _, r in ranked[:limit])

def prose_metrics(prose):
    """Uses the existing editorial filter; caller supplies prose, not the menu/receipt."""
    require(isinstance(prose, str), "Prose required")
    lines = narrative_lines(prose)
    text = "\n".join(lines)
    counts = Counter(" ".join(x.casefold().split()) for x in lines if len(tokens(x)) >= 8)
    return {"words": narrative_words(prose), "characters": len(text),
            "characters_without_whitespace": sum(not c.isspace() for c in text),
            "paragraph_lines": len(lines), "repeated_long_lines": sum(n-1 for n in counts.values()),
            "literary_score": None, "semantic_review_required": True}

def partition_audit(cases):
    """Reject connected lineage/source components crossing the three partitions."""
    require(isinstance(cases, (list, tuple)) and bool(cases), "Cases required")
    ids, owners = set(), {}
    counts = Counter()
    for c in cases:
        require(isinstance(c, dict) and set(c) == {"id", "partition", "lineages", "source_hashes"}, "Invalid case")
        cid = ident(c["id"])
        require(cid not in ids and c["partition"] in PARTITIONS, "Duplicate case or invalid partition")
        ids.add(cid)
        p = c["partition"]
        counts[p] += 1
        for key in ("lineages", "source_hashes"):
            values = c[key]
            require(isinstance(values, (tuple, list)) and bool(values), "Missing provenance")
            for value in values:
                nonempty(value)
                if key == "source_hashes":
                    require(re.fullmatch(r"[0-9a-f]{64}", value) is not None, "Invalid source hash")
                token = (key, value)
                require(owners.get(token, p) == p, "Partition leakage")
                owners[token] = p
    return {"counts": {p: counts[p] for p in PARTITIONS},
            "complete": all(counts[p] > 0 for p in PARTITIONS),
            "structural_only": True}

def qualification(metrics, critical_regressions, unauthorized_promotions, independent_review):
    """No certification: a screening gate, missing evidence remains HOLD.

    Ratios require numerator/denominator and independent evidence references.
    Reduction measures use baseline/current counts or times (same units and workload).
    """
    require(isinstance(metrics, dict) and set(metrics) <= set(METRICS), "Unknown metric")
    require(type(independent_review) is bool, "Review status must be explicit")
    for n in (critical_regressions, unauthorized_promotions):
        require(n is None or (type(n) is int and n >= 0), "Invalid incident count")
    results = {}
    for key, threshold in METRICS.items():
        record = metrics.get(key)
        if record is None:
            results[key] = {"status": "MISSING", "target": threshold}
            continue
        require(isinstance(record, dict) and set(record) == {"numerator", "denominator", "evidence", "population"}, "Invalid metric record")
        n, d = record["numerator"], record["denominator"]
        require(type(n) is int and type(d) is int and d > 0, "Invalid denominator")
        require(n <= d and (n >= 0 or key.endswith("_reduction")), "Invalid numerator")
        require(isinstance(record["evidence"], (tuple, list)) and bool(record["evidence"]), "Evidence required")
        for ref in record["evidence"]:
            nonempty(ref)
        nonempty(record["population"])
        value = n/d
        results[key] = {"status": "PASS" if value >= threshold else "FAIL", "target": threshold, "value": value}
    ready = (all(r["status"] == "PASS" for r in results.values()) and
             critical_regressions == 0 and unauthorized_promotions == 0 and independent_review)
    return {"status": "REVIEW_READY" if ready else "HOLD", "metrics": results,
            "critical_regressions": critical_regressions, "unauthorized_promotions": unauthorized_promotions,
            "independent_review": independent_review, "certified": False}

def feedback_record(literal, scope, evidence, source_sha256, kind):
    """Create an immutable-by-digest proposal, never modify author policy."""
    nonempty(literal); nonempty(scope)
    require(kind in ("praise", "criticism", "correction", "suggestion"), "Invalid feedback kind")
    require(re.fullmatch(r"[0-9a-f]{64}", source_sha256) is not None, "Invalid source digest")
    require(isinstance(evidence, (tuple, list)) and bool(evidence), "Evidence required")
    for ref in evidence:
        nonempty(ref)
    value = {"literal": literal, "scope": scope, "evidence": list(evidence),
             "source_sha256": source_sha256, "kind": kind,
             "status": "PROPOSAL_ONLY", "policy_changed": False}
    return {**value, "record_sha256": digest(value)}
