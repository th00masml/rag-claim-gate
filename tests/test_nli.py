import builtins
import pytest
from rag_claim_gate import Chunk, GateConfig, verify_answer
from rag_claim_gate.nli import CrossEncoderNLI

class FakeNLI:
    def __init__(self, label='entailment', score=0.95):
        self.label, self.score, self.calls = label, score, 0
    def verify(self, premise, hypothesis):
        self.calls += 1
        return self.label, self.score

C = Chunk('c', 'doc', 'Revenue was 100 in 2025.')

def test_missing_anchor_skips_nli():
    checker = FakeNLI()
    assert verify_answer('Revenue was 101 [c].', [C], nli_checker=checker).status == 'UNSUPPORTED_CLAIM'
    assert checker.calls == 0

def test_contradiction():
    assert verify_answer('Revenue was 100 [c].', [C], nli_checker=FakeNLI('contradiction')).status == 'CONFLICT'

def test_entailment_and_neutral():
    assert verify_answer('Revenue was 100 [c].', [C], nli_checker=FakeNLI()).status == 'PASS'
    assert verify_answer('Revenue was 100 [c].', [C], nli_checker=FakeNLI('entailment', 0.3)).status == 'UNSUPPORTED_CLAIM'
    assert verify_answer('Revenue was 100 [c].', [C], nli_checker=FakeNLI('neutral')).status == 'UNSUPPORTED_CLAIM'

def test_missing_dependency_is_lazy(monkeypatch):
    original = builtins.__import__
    def blocked(name, *args, **kwargs):
        if name.startswith('sentence_transformers'):
            raise ImportError('simulated missing dependency')
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', blocked)
    with pytest.raises(ImportError, match='rag-claim-gate\\[nli\\]'):
        CrossEncoderNLI('test')
