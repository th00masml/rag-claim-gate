# rag-claim-gate

A lightweight, deterministic post-generation RAG claim gate. Citations alone do not guarantee that generated numbers, dates, codes, or document versions agree with retrieved evidence. This library flags **numerical drift**, **unsupported anchors**, **version mixing**, and **stale citations** without an LLM dependency in core.

## Pipeline

1. Split response into sentences, extract citation IDs and normalized anchors.
2. Resolve cited chunks (or best lexical match when uncited).
3. Compare anchors and lexical overlap against selected evidence.
4. Optionally run a local NLI cross-encoder **only after** anchor and lexical checks pass.
5. Aggregate `PASS`, `ABSTAIN`, `CONFLICT`, or `UNSUPPORTED_CLAIM`, with per-sentence evidence, version conflicts, and stale warnings.

`stale_warnings` are advisory, not an automatic failure. Lexical and anchor checks cannot prove semantic entailment; the NLI fallback is also fallible. This is a synthetic baseline, not a production safety guarantee.

## Install

```bash
pip install -e '.[dev]'
# Optional: pip install -e '.[nli]'
```

## Pure deterministic

```python
from rag_claim_gate import Chunk, GateConfig, verify_answer

chunks = [Chunk('c1', 'report', 'Revenue was 1000.50 on 2025-12-31.', version='v1')]
result = verify_answer('Revenue was 1 000,50 on 31.12.2025 [c1].', chunks)
print(result.status, result.claim_results)
```

## Optional NLI

```python
from rag_claim_gate import GateConfig, verify_answer

result = verify_answer('Revenue was 1000.50 [c1].', chunks,
                       config=GateConfig(use_nli=True))
```

Pass a custom `nli_checker` implementing `verify(premise, hypothesis)` to avoid model downloads and control inference. `CrossEncoderNLI` imports `sentence-transformers` only when constructed; model downloads may occur on initialization. Validate the selected checkpoint's label mapping before production use.

## Synthetic baseline (seed 42, 60 cases)

| Metric | Value |
|---|---:|
| Unsupported Anchor Detection Recall | 1.0 |
| Version-Mix Detection Recall | 1.0 |
| Abstention Precision | 1.0 |
| Abstention Recall | 1.0 |
| Latency p95 (ms) | 0.1655 |
| PASS accuracy | 1.0 |
| Stale warning recall | 1.0 |

Latency depends on hardware and load. See `benchmarks/results.json` for the recorded run.

## Run

```bash
PYTHONPATH=src python -m pytest -q
python benchmarks/eval_gate.py
```
