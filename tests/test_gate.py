from rag_claim_gate import Chunk, verify_answer

def chunk(text='Revenue was 1000.50 on 2025-12-31 with ERR_404.', **kw):
    return Chunk('a', 'doc', text, version='v1', **kw)

def test_pass():
    assert verify_answer('Revenue was 1 000,50 on 31.12.2025 with ERR_404 [a].', [chunk()]).status == 'PASS'

def test_drift():
    for answer in ['Revenue was 1000.51 [a].', 'Revenue had ERR_405 [a].']:
        assert verify_answer(answer, [chunk()]).status == 'UNSUPPORTED_CLAIM'

def test_version_mix():
    cs = [chunk(), Chunk('b', 'doc', 'Revenue was 2000.50.', 'v2')]
    assert verify_answer('Revenue was 1000.50 [a]. Revenue was 2000.50 [b].', cs).status == 'CONFLICT'

def test_staleness():
    cs = [chunk(updated_at='2025-01-01'), Chunk('b', 'doc', 'Revenue was 2000.50.', 'v2', '2026-01-01')]
    assert verify_answer('Revenue was 1000.50 [a].', cs).stale_warnings

def test_abstain():
    assert verify_answer('Hello.', []).status == 'ABSTAIN'
    assert verify_answer('Unrelated astronomy topic.', [chunk()]).status == 'ABSTAIN'
