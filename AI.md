# AI in rag-claim-gate

## Where AI fits

`rag-claim-gate` is designed for **AI-generated answers in retrieval-augmented generation (RAG)**. A typical RAG application retrieves source passages, asks a language model to generate an answer, and then passes the answer and retrieved `Chunk` objects to `verify_answer` before showing the result.

The gate does **not** generate answers, call an LLM, search for evidence, or retrain a model. Its default validation path is deterministic and uses only Python's standard library. This separation makes the checks auditable and avoids turning claim validation into another unconstrained generation step.

## Optional AI-assisted verification

The optional `CrossEncoderNLI` adapter uses a local natural-language inference model (`sentence-transformers` extra) to assess a premise/hypothesis pair. It is not an LLM-based agent. NLI runs only when the sentence has matching evidence, no missing anchors, and sufficient lexical overlap. It may return `entailment`, `contradiction`, or `neutral` with a score.

A contradiction above the configured threshold produces `CONFLICT`. Neutral or insufficient entailment produces `UNSUPPORTED_CLAIM`. NLI is not guaranteed to be calibrated or correct across domains; model choice and label mapping must be validated independently.

## What AI does not prove

- A citation is not proof that a claim is supported.
- Lexical overlap and matching anchors are not semantic entailment.
- A local NLI model can make false-positive and false-negative judgments.
- A `PASS` is a verdict under enabled checks, not a guarantee of factual truth.
- The synthetic baseline is not evidence of real-world generalization.

## Recommended evaluation for AI applications

1. Evaluate against human-labeled claims and source passages from the intended domain.
2. Include numerical drift, missing citations, unsupported codes, version mixing, and stale evidence.
3. Report precision and recall by error category, including false positives.
4. Test both deterministic-only and NLI-enabled configurations.
5. Track latency, model version, thresholds, and changes in retrieval behavior.
6. Route uncertain or conflicting answers to a safe application-level fallback or human review.

See [README.md](README.md) for the API and [PREREG.md](PREREG.md) for the recorded synthetic evaluation protocol.

## AI-assisted development disclosure

AI assistance was used in preparing implementation and documentation during this repository's development. This statement is a transparency disclosure, not a claim that the code or benchmark has undergone independent expert review. Users should inspect the source, run tests, and validate behavior for their own deployment.
