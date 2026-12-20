<picture>
<source media="(prefers-color-scheme: dark)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/hero-dark.svg?sanitize=true">
<source media="(prefers-color-scheme: light)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/hero-light.svg?sanitize=true">
<img src="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/hero-light.svg?sanitize=true" width="100%" alt="RAG Claim Gate pixel-art evidence conveyor">
</picture>

**THE CLAIM FOUNDRY.** A lightweight, deterministic post-generation claim verification gate for retrieval-augmented generation (RAG). No LLM calls and no mandatory third-party runtime dependencies in core. The optional local NLI adapter is loaded only when requested.

A citation is not a guarantee. An answer can cite the right report while changing `1000.50` to `1000.51`, inventing an error code, or combining statements from incompatible document revisions. `rag-claim-gate` is designed to catch these observable failures **after generation and before the answer reaches a user**.

### What it catches

- **Numerical drift:** compare normalized numbers, percentages, dates, and codes with cited evidence.
- **Unsupported claims:** flag missing anchors and weak lexical overlap.
- **Version mixing:** detect citations to multiple versions of the same `doc_id`.
- **Stale evidence:** warn when a newer retrieved chunk exists but was not used.
- **Optional NLI:** apply a local cross-encoder only to claims that passed deterministic anchor and overlap checks.

It produces one of four verdicts: `PASS`, `ABSTAIN`, `CONFLICT`, or `UNSUPPORTED_CLAIM`, together with per-sentence diagnostics.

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

1. **CLAIM:** split the answer into sentences, preserving common abbreviations and decimal points.
2. **CITE:** resolve `[chunk_id]` references; without explicit citations, choose the highest-overlap chunk when its score meets the threshold.
3. **ANCHOR:** extract numbers, dates, and codes, normalize their representations, and compare against the selected evidence. Missing anchors and low lexical overlap prevent a deterministic pass.
4. **NLI (optional):** send eligible sentences to a local cross-encoder for entailment, contradiction, or neutral classification.
5. **RESULT:** detect version conflicts across used chunks, attach staleness warnings, and aggregate per-sentence outcomes.

### Verdicts and their meaning

| Status | Interpretation | Suggested application behavior |
|:--|:--|:--|
| `PASS` | All evaluated claims passed the enabled checks. | Return the answer with its citations. |
| `ABSTAIN` | No evidence matched, or the input was empty. | Ask for retrieval or respond that evidence is insufficient. |
| `CONFLICT` | Mixed document versions or an NLI contradiction above threshold. | Hold the answer and resolve conflicting evidence. |
| `UNSUPPORTED_CLAIM` | Missing anchors, weak lexical overlap, or insufficient NLI entailment. | Regenerate with better evidence or remove unsupported claims. |

These application behaviors are suggestions, not actions performed by the library. **Stale-source warnings are advisory:** they do not automatically change `PASS` into a failure.

## Installation

Requires **Python 3.10+**. Packaging uses Hatchling; `dependencies = []` keeps the core small.

```bash
git clone git@github.com:th00masml/rag-claim-gate.git
cd rag-claim-gate
python -m pip install -e '.[dev]'

# Only if you want local NLI inference:
python -m pip install -e '.[nli]'
```

## Quick start: deterministic mode

```python
from rag_claim_gate import Chunk, GateConfig, verify_answer

chunks = [
    Chunk(
        chunk_id="c1",
        doc_id="quarterly-report",
        text="Revenue was 1000.50 on 2025-12-31.",
        version="v1",
        updated_at="2025-12-31",
    )
]

verdict = verify_answer(
    "Revenue was 1 000,50 on 31.12.2025 [c1].",
    chunks,
    config=GateConfig(),
)

print(verdict.status)  # PASS
for claim in verdict.claim_results:
    print(claim.sentence, claim.status, claim.missing_anchors)
```

The library normalizes common decimal and date representations. For example, `1 000,50` and `1000.50` are compared as the same numeric anchor; `31.12.2025` and `2025-12-31` normalize to the same date.

### What happens when an anchor drifts?

```python
bad = verify_answer("Revenue was 1000.51 [c1].", chunks)
print(bad.status)  # UNSUPPORTED_CLAIM
print([(a.kind, a.raw) for a in bad.claim_results[0].missing_anchors])
# [('number', '1000.51')]
```

A wrong number can be caught even when the citation points to an existing chunk. This is a deterministic mismatch, not an LLM judgment.

### What happens when versions are mixed?

```python
versions = [
    Chunk("old", "policy", "The limit is 100.", version="v1"),
    Chunk("new", "policy", "The limit is 200.", version="v2"),
]
result = verify_answer(
    "The limit is 100 [old]. The limit is 200 [new].",
    versions,
)
print(result.status)  # CONFLICT
print(result.version_conflicts)
```

Version mixing is detected across the answer, not just inside a single sentence. A newer, unused chunk can also produce `stale_warnings` when its `updated_at` or version is higher than that of a used chunk.

## API reference

```python
verify_answer(
    answer: str,
    chunks: list[Chunk],
    config: GateConfig | None = None,
    nli_checker: NLIChecker | None = None,
) -> GateVerdict
```

**Inputs**

- `answer`: generated text, optionally containing citations such as `[c1]` or `[doc:v2]`.
- `chunks`: retrieved evidence, each with `chunk_id`, `doc_id`, `text`, and optional `version` and `updated_at`.
- `config`: validation switches and thresholds.
- `nli_checker`: optional custom checker implementing `verify(premise, hypothesis) -> tuple[str, float]`.

**Output**

- `status`: aggregate gate verdict.
- `claim_results`: sentence text, cited and matched chunk IDs, status, missing anchors, lexical overlap, and optional NLI result.
- `version_conflicts`: documents with multiple matched versions.
- `stale_warnings`: newer unused evidence for a document that was cited.
- `latency_ms`: elapsed verification time, measured using `time.perf_counter()`.

### Configuration

| Setting | Default | Purpose |
|:--|:--|:--|
| `require_all_anchors` | `True` | Require each extracted answer anchor in selected evidence. |
| `detect_version_mix` | `True` | Enable cross-answer version conflict detection. |
| `detect_staleness` | `True` | Report newer unused evidence. |
| `min_lexical_overlap` | `0.25` | Minimum lexical support for a claim. |
| `use_nli` | `False` | Enable optional local NLI. |
| `nli_model` | `cross-encoder/nli-deberta-v3-small` | Default model identifier. |
| `nli_entailment_threshold` | `0.6` | Minimum entailment score. |
| `nli_contradiction_threshold` | `0.7` | Contradiction score required to raise `CONFLICT`. |

## AI in this project

**AI is the source of the answers being checked, not a requirement for the core validator.** In a typical RAG application, a retriever collects passages, an LLM generates a cited answer, and `verify_answer` checks that answer against the retrieved chunks before the application displays it. The gate itself does not generate text, perform retrieval, call a remote model, or train a model.

The default path is deterministic and auditable. If enabled, a **local NLI cross-encoder** adds a semantic signal only after anchor and lexical checks succeed. This optional model can label a claim as entailment, contradiction, or neutral, but its score is not a guarantee of factual correctness. `PASS` means the answer passed the enabled checks, **not** that the claim has been mathematically proved true.

**AI-assisted development disclosure:** AI assistance was used in preparing parts of the implementation and documentation. The project has unit tests and a synthetic benchmark, but no claim of independent expert audit or real-world validation is made. See [AI.md](AI.md) for the fuller discussion of AI boundaries, evaluation safeguards, and transparency.

## Optional NLI fallback

```python
from rag_claim_gate import GateConfig, verify_answer

verdict = verify_answer(
    "Revenue was 1000.50 [c1].",
    chunks,
    config=GateConfig(use_nli=True),
)
```

`sentence-transformers` is imported only when `CrossEncoderNLI` is instantiated. Model initialization may download weights. A custom `nli_checker` can be injected for offline inference or tests without fetching a model.

NLI is **not** called when a sentence has missing anchors, no matched chunk, or insufficient lexical overlap. A qualifying high-confidence contradiction produces `CONFLICT`; neutral or insufficient entailment produces `UNSUPPORTED_CLAIM`. Check label mapping and score calibration for the selected model before production use.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-dark.svg?sanitize=true">
<source media="(prefers-color-scheme: light)" srcset="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-light.svg?sanitize=true">
<img src="https:&#47;&#47;raw.githubusercontent.com/th00masml/rag-claim-gate/main/assets/readme/divider-signal-light.svg?sanitize=true" width="100%" alt="Animated signal separator">
</picture>

## Evaluation: synthetic baseline

The reproducible smoke benchmark uses **seed 42**, **60 cases**, and five balanced categories: `pass`, `numerical_drift`, `version_mix`, `stale_source`, and `unsupported_abstain` (12 cases each). It runs in pure deterministic mode, without NLI. The recorded output is in [`benchmarks/results.json`](benchmarks/results.json).

| Metric | Recorded baseline |
|:--|--:|
| Unsupported Anchor Detection Recall | 100% |
| Version-Mix Detection Recall | 100% |
| Abstention Precision | 100% |
| Abstention Recall | 100% |
| PASS accuracy | 100% |
| Stale warning recall | 100% |
| Latency p95 (ms) | 0.1655 |

**Important:** these are results from small, templated synthetic cases, not independent production validation. Timing depends on the machine and workload. [`PREREG.md`](PREREG.md) records metric definitions, thresholds, and the explicit limitation that the evaluation protocol was documented **after** the initial baseline run.

```bash
PYTHONPATH=src python -m pytest -q
python benchmarks/eval_gate.py
```

The benchmark prints a Markdown table and updates `benchmarks/results.json`. The unit tests cover anchor normalization, drift, version mixing, staleness, abstention, and mocked NLI fallback.

## Limitations and intended scope

- **Not a semantic proof system:** matching tokens and anchors does not establish that a whole sentence follows from the source.
- **Regex coverage is intentionally limited:** uncommon date, currency, and code formats may require additional rules.
- **Citation correctness is conditional:** the gate checks selected chunks, not whether retrieval found every relevant document.
- **Version metadata matters:** missing or inconsistent `doc_id`, `version`, or `updated_at` reduces version/staleness detection.
- **No automatic remediation:** the library reports findings; the calling application decides whether to retry, abstain, or show an answer.
- **Synthetic evaluation only:** the baseline does not establish multilingual, adversarial, or real-world recall.

This is best used as a transparent **post-generation guardrail**, alongside retrieval quality checks, source governance, application logging, and human review where warranted.

## Repository map

```text
src/rag_claim_gate/
  models.py     Chunk, GateConfig, Anchor, ClaimResult, GateVerdict
  anchors.py    sentence splitting, citation parsing, anchor normalization
  checks.py     lexical overlap, version conflicts, staleness
  gate.py       verify_answer orchestration
  nli.py        optional lazy local cross-encoder adapter
tests/          deterministic unit tests and fake NLI
benchmarks/     seeded evaluation and JSON baseline
assets/readme/  dark/light pixel-art SVG illustrations
AI.md          AI integration, limitations, and disclosure
PREREG.md       metric definitions, targets, and evaluation limitations
```

The pixel-art factory is a visual metaphor for the actual validation stages. Artwork uses transparent backgrounds, dark/light variants, and reduced-motion-aware animation.
