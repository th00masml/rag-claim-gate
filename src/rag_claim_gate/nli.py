import math
from typing import Protocol

class NLIChecker(Protocol):
    def verify(self, premise: str, hypothesis: str) -> tuple[str, float]: ...

class CrossEncoderNLI:
    def __init__(self, model_name: str, device: str | None = None):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as exc:
            raise ImportError('Install optional NLI dependencies: pip install "rag-claim-gate[nli]"') from exc
        self.model = CrossEncoder(model_name, device=device)
        raw_map = getattr(self.model.model.config, 'id2label', {})
        self.labels = {int(k): str(v).lower() for k, v in raw_map.items()}

    def verify(self, premise: str, hypothesis: str) -> tuple[str, float]:
        scores = self.model.predict([(premise, hypothesis)], apply_softmax=False)
        row = scores[0]
        logits = [float(x) for x in row]
        offset = max(logits)
        exp = [math.exp(x - offset) for x in logits]
        probs = [x / sum(exp) for x in exp]
        idx = max(range(len(probs)), key=probs.__getitem__)
        label = self.labels.get(idx, '').lower()
        if label not in {'entailment', 'contradiction', 'neutral'}:
            # DeBERTa NLI checkpoints conventionally use contradiction, entailment, neutral.
            label = {0: 'contradiction', 1: 'entailment', 2: 'neutral'}.get(idx, 'neutral')
        return label, probs[idx]
