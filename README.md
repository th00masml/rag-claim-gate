<picture>
<source media="(prefers-color-scheme: dark)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/hero-dark.svg?sanitize=true">
<source media="(prefers-color-scheme: light)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/hero-light.svg?sanitize=true">
<img src="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/hero-light.svg?sanitize=true" width="100%" alt="RAG Claim Gate pixel-art evidence conveyor">
</picture>

**THE CLAIM FOUNDRY.** A deterministic post-generation evidence gate for RAG. Citations can look convincing while an answer silently changes numbers, invents codes, or mixes document versions. This library verifies sentence-level evidence without calling an LLM in core.

- **Numerical drift:** normalize and check numbers, dates, percentages and codes.
- **Unsupported claims:** detect missing anchors and weak lexical overlap.
- **Version mixing:** flag multiple versions of the same `doc_id` in one answer.
- **Stale evidence:** warn when a newer retrieved chunk was not used.
- **Optional NLI:** local cross-encoder fallback only after anchor and overlap checks pass.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-dark.svg?sanitize=true">
<source media="(prefers-color-scheme: light)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-light.svg?sanitize=true">
<img src="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-light.svg?sanitize=true" width="100%" alt="Animated signal separator">
</picture>

## How the foundry works

<picture>
<source media="(prefers-color-scheme: dark)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/flow-dark.svg?sanitize=true">
<source media="(prefers-color-scheme: light)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/flow-light.svg?sanitize=true">
<img src="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/flow-light.svg?sanitize=true" width="100%" alt="Claim, citation, anchor, optional NLI and verdict processing stations">
</picture>

1. **CLAIM:** split the answer into sentences, preserving abbreviations and decimal points.
2. **CITE:** resolve `[chunk_id]` references; without citations, use the best lexical match above threshold.
3. **ANCHOR:** normalize numbers, dates and codes; reject missing anchors or insufficient lexical support.
4. **NLI (optional):** evaluate only eligible claims using a local cross-encoder.
5. **RESULT:** detect mixed versions, attach stale warnings, and aggregate sentence verdicts.

| Verdict | Meaning |
|:--|:--|
| `PASS` | Claims passed enabled checks. |
| `ABSTAIN` | No evidence matched or input was empty. |
| `CONFLICT` | Mixed document versions or high-confidence NLI contradiction. |
| `UNSUPPORTED_CLAIM` | Missing anchors, weak overlap or insufficient NLI entailment. |

> `stale_warnings` are advisory, not automatic failures. Lexical and anchor checks do not prove semantic entailment.

## Install

Python 3.10+, Hatchling, no mandatory runtime dependencies.

```bash
python -m pip install -e '.[dev]'
# Optional:
python -m pip install -e '.[nli]'
```

## Deterministic verification

```python
from rag_claim_gate import Chunk, GateConfig, verify_answer

chunks = [Chunk(
    chunk_id='c1', doc_id='report',
    text='Revenue was 1000.50 on 2025-12-31.',
    version='v1', updated_at='2025-12-31',
)]

verdict = verify_answer(
    'Revenue was 1 000,50 on 31.12.2025 [c1].',
    chunks,
    config=GateConfig(),
)
print(verdict.status)  # PASS
for claim in verdict.claim_results:
    print(claim.sentence, claim.status, claim.missing_anchors)
```

`verify_answer(answer, chunks, config=None, nli_checker=None) -> GateVerdict` returns `status`, `claim_results` (sentence, citations, matched chunks, missing anchors, overlap, NLI label/score), `version_conflicts`, `stale_warnings`, and `latency_ms`.

## Optional NLI

```python
from rag_claim_gate import GateConfig, verify_answer

verdict = verify_answer(
    'Revenue was 1000.50 [c1].',
    chunks,
    config=GateConfig(use_nli=True),
)
```

The default model name is `cross-encoder/nli-deberta-v3-small`. `sentence-transformers` loads lazily when `CrossEncoderNLI` is instantiated; model initialization may download weights. For offline tests, inject a fake or local `nli_checker` implementing `verify(premise, hypothesis) -> (label, score)`. Check the chosen checkpoint's label mapping before production use. Defaults: `min_lexical_overlap=0.25`, `nli_entailment_threshold=0.6`, `nli_contradiction_threshold=0.7`.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-dark.svg?sanitize=true">
<source media="(prefers-color-scheme: light)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-light.svg?sanitize=true">
<img src="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-light.svg?sanitize=true" width="100%" alt="Animated signal separator">
</picture>

## Synthetic baseline

Seed 42, 60 templated cases (12 each: `pass`, `numerical_drift`, `version_mix`, `stale_source`, `unsupported_abstain`). See [`benchmarks/results.json`](benchmarks/results.json).

| Metric | Baseline |
|:--|--:|
| Unsupported Anchor Detection Recall | 100% |
| Version-Mix Detection Recall | 100% |
| Abstention Precision | 100% |
| Abstention Recall | 100% |
| PASS accuracy | 100% |
| Stale warning recall | 100% |
| Latency p95 (ms) | 0.1655 |

This is a synthetic smoke test, **not production validation**. Timing is hardware-dependent. [`PREREG.md`](PREREG.md) defines metrics and targets, and notes that the protocol was documented after the baseline run.

```bash
PYTHONPATH=src python -m pytest -q
python benchmarks/eval_gate.py
```

## Repository map

```text
src/rag_claim_gate/
  models.py    chunks, configuration and verdict models
  anchors.py   sentence, citation and anchor extraction
  checks.py    overlap, version conflicts and staleness
  gate.py      verify_answer orchestration
  nli.py       optional lazy cross-encoder adapter
tests/         deterministic unit tests and fake NLI
benchmarks/    synthetic evaluation and JSON results
assets/readme/ theme-aware animated pixel-art SVGs
```

All illustrations use transparent backgrounds, dark/light variants and reduced-motion-aware animation.
