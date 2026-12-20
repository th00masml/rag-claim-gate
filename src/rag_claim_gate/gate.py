import time
import re
from .models import Chunk, GateConfig, ClaimResult, GateVerdict
from .anchors import split_sentences, extract_citations, extract_anchors
from .checks import lexical_overlap, check_version_mixing, check_staleness
from .nli import NLIChecker, CrossEncoderNLI

def verify_answer(answer: str, chunks: list[Chunk], config: GateConfig | None = None,
                  nli_checker: NLIChecker | None = None) -> GateVerdict:
    start = time.perf_counter()
    config = config or GateConfig()
    if not answer.strip() or not chunks:
        return GateVerdict('ABSTAIN', [], [], [], (time.perf_counter() - start) * 1000)
    by_id = {c.chunk_id: c for c in chunks}
    results = []
    checker = nli_checker
    for sentence in split_sentences(answer):
        citations = extract_citations(sentence)
        clean = re.sub(r'\[[^]]+\]', '', sentence).strip()
        if citations:
            selected = [by_id[c] for c in citations if c in by_id]
        else:
            scored = sorted(((lexical_overlap(clean, c.text), c) for c in chunks), key=lambda x: x[0], reverse=True)
            selected = [scored[0][1]] if scored and scored[0][0] >= config.min_lexical_overlap else []
        overlap = max((lexical_overlap(clean, c.text) for c in selected), default=0.0)
        evidence = {(a.kind, a.normalized) for c in selected for a in extract_anchors(c.text)}
        missing = [a for a in extract_anchors(clean) if (a.kind, a.normalized) not in evidence]
        status = 'PASS' if selected and overlap >= config.min_lexical_overlap and (not missing or not config.require_all_anchors) else 'UNSUPPORTED_CLAIM'
        if not selected:
            status = 'ABSTAIN' if not citations else 'UNSUPPORTED_CLAIM'
        label = score = None
        if (config.use_nli or nli_checker is not None) and selected and not missing and overlap >= config.min_lexical_overlap:
            if checker is None:
                checker = CrossEncoderNLI(config.nli_model)
            label, score = checker.verify('\n'.join(c.text for c in selected), clean)
            if label == 'contradiction' and score >= config.nli_contradiction_threshold:
                status = 'CONFLICT'
            elif label != 'entailment' or score < config.nli_entailment_threshold:
                status = 'UNSUPPORTED_CLAIM'
        results.append(ClaimResult(sentence, citations, status, missing, [c.chunk_id for c in selected], overlap, label, score))
    conflicts = check_version_mixing(results, by_id) if config.detect_version_mix else []
    used = {cid for r in results for cid in r.matched_chunk_ids}
    stale = check_staleness(used, chunks) if config.detect_staleness else []
    if conflicts or any(r.status == 'CONFLICT' for r in results):
        status = 'CONFLICT'
    elif all(not r.matched_chunk_ids for r in results):
        status = 'ABSTAIN'
    elif any(r.status in {'UNSUPPORTED_CLAIM', 'ABSTAIN'} for r in results):
        status = 'UNSUPPORTED_CLAIM'
    else:
        status = 'PASS'
    return GateVerdict(status, results, conflicts, stale, (time.perf_counter() - start) * 1000)
