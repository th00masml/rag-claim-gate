import re
from .models import Chunk, ClaimResult

def lexical_overlap(sentence: str, chunk_text: str) -> float:
    def tokens(s):
        return {w for w in re.findall(r'\w+', s.lower()) if len(w) > 2}
    query = tokens(re.sub(r'\[[^]]+\]', '', sentence))
    return len(query & tokens(chunk_text)) / len(query) if query else 0.0

def check_version_mixing(claim_results: list[ClaimResult], chunks_by_id: dict[str, Chunk]) -> list[dict]:
    versions = {}
    for claim in claim_results:
        for cid in claim.matched_chunk_ids:
            chunk = chunks_by_id.get(cid)
            if chunk and chunk.version is not None:
                versions.setdefault(chunk.doc_id, {}).setdefault(chunk.version, set()).add(cid)
    return [{'doc_id': doc, 'versions': sorted(v), 'chunk_ids': sorted(set.union(*v.values()))}
            for doc, v in versions.items() if len(v) > 1]

def _version_key(v: str | None):
    if not v:
        return ()
    return tuple((1, int(x)) if x.isdigit() else (0, x.lower()) for x in re.findall(r'\d+|[a-zA-Z]+', v))

def check_staleness(used_chunk_ids: set[str], all_chunks: list[Chunk]) -> list[dict]:
    by_id = {c.chunk_id: c for c in all_chunks}
    warnings = []
    for cid in sorted(used_chunk_ids):
        old = by_id.get(cid)
        if old is None:
            continue
        for new in all_chunks:
            if new.doc_id != old.doc_id or new.chunk_id in used_chunk_ids:
                continue
            newer_date = bool(new.updated_at and old.updated_at and new.updated_at > old.updated_at)
            newer_version = bool(new.version and old.version and _version_key(new.version) > _version_key(old.version))
            if newer_date or newer_version:
                warnings.append({'doc_id': old.doc_id, 'used_chunk_id': cid, 'newer_chunk_id': new.chunk_id})
    return warnings
