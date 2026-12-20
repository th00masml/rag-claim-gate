# Preregistered evaluation protocol (v0.1)

**Scope:** synthetic, deterministic, post-generation gate without NLI. This document records the baseline design and thresholds; it was written after the first baseline execution and is **not** a claim of prospective preregistration.

- **Seed:** `42`; five balanced categories, 12 examples each (60 total): `pass`, `numerical_drift`, `version_mix`, `stale_source`, `unsupported_abstain`.
- **Unsupported Anchor Detection Recall:** proportion of injected numerical-drift cases assigned `UNSUPPORTED_CLAIM`. Target >= 0.95.
- **Version-Mix Detection Recall:** proportion of mixed-version cases assigned `CONFLICT`. Target >= 0.95.
- **Abstention Precision:** correctly abstained unsupported-abstain cases / all `ABSTAIN` predictions. Target >= 0.90.
- **Abstention Recall:** correctly abstained unsupported-abstain cases / all unsupported-abstain cases. Target >= 0.90.
- **Latency p95 (ms):** nearest-rank-like sample quantile at sorted index `int(0.95 * (n-1))`, on the benchmark machine, excluding model loading. Target < 10 ms.
- **Secondary checks:** PASS accuracy >= 0.95 and stale warning recall >= 0.95.

Default gate thresholds: `min_lexical_overlap=0.25`, `nli_entailment_threshold=0.6`, `nli_contradiction_threshold=0.7`. The benchmark does not exercise NLI.

**Limitations:** small templated examples, shared lexical patterns, no multilingual or adversarial holdout, no independent annotation, and machine-specific timing. These numbers must not be interpreted as production generalization. Future changes should report new results separately without rewriting this baseline.
