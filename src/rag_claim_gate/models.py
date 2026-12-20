from dataclasses import dataclass, field

@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    version: str | None = None
    updated_at: str | None = None

@dataclass
class GateConfig:
    require_all_anchors: bool = True
    detect_version_mix: bool = True
    detect_staleness: bool = True
    min_lexical_overlap: float = 0.25
    use_nli: bool = False
    nli_model: str = "cross-encoder/nli-deberta-v3-small"
    nli_entailment_threshold: float = 0.6
    nli_contradiction_threshold: float = 0.7

@dataclass
class Anchor:
    kind: str
    raw: str
    normalized: str

@dataclass
class ClaimResult:
    sentence: str
    cited_chunk_ids: list[str]
    status: str
    missing_anchors: list[Anchor] = field(default_factory=list)
    matched_chunk_ids: list[str] = field(default_factory=list)
    lexical_overlap: float = 0.0
    nli_label: str | None = None
    nli_score: float | None = None

@dataclass
class GateVerdict:
    status: str
    claim_results: list[ClaimResult]
    version_conflicts: list[dict]
    stale_warnings: list[dict]
    latency_ms: float
