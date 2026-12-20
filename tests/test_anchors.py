from rag_claim_gate.anchors import split_sentences, extract_citations, extract_anchors

def test_split():
    assert len(split_sentences('Np. art. 12 ma 3.14 punktu. Kolejne zdanie.')) == 2
    assert len(split_sentences('Use e.g. this. Next item.')) == 2

def test_citations():
    assert extract_citations('A [chunk_id] [1] [doc:v2] [1]') == ['chunk_id', '1', 'doc:v2']

def test_normalization():
    assert extract_anchors('1 000,50')[0].normalized == extract_anchors('1000.50')[0].normalized
    assert extract_anchors('31.12.2025')[0].normalized == '2025-12-31'
    assert ('code', 'ERR_404') in [(a.kind, a.normalized) for a in extract_anchors('ERR_404')]
