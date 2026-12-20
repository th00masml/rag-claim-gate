"""Deterministic synthetic smoke benchmark, not a real-world validation."""
import json
import random
import statistics
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from rag_claim_gate import Chunk, verify_answer

SEED = 42

def cases():
    rng = random.Random(SEED)
    for category in ('pass', 'numerical_drift', 'version_mix', 'stale_source', 'unsupported_abstain'):
        for i in range(12):
            value = rng.randint(100, 999)
            base = Chunk('a', f'doc{i}', f'The measured revenue was {value}.', 'v1', '2025-01-01')
            if category == 'pass':
                answer, chunks = f'The measured revenue was {value} [a].', [base]
            elif category == 'numerical_drift':
                answer, chunks = f'The measured revenue was {value + 1} [a].', [base]
            elif category == 'version_mix':
                answer = f'The measured revenue was {value} [a]. The measured revenue was {value + 1} [b].'
                chunks = [base, Chunk('b', f'doc{i}', f'The measured revenue was {value + 1}.', 'v2', '2026-01-01')]
            elif category == 'stale_source':
                answer = f'The measured revenue was {value} [a].'
                chunks = [base, Chunk('b', f'doc{i}', f'The measured revenue was {value + 1}.', 'v2', '2026-01-01')]
            else:
                answer, chunks = 'Completely unrelated astronomy discussion.', [base]
            yield category, answer, chunks

def ratio(n, d):
    return round(n / d, 4) if d else 0.0

def main():
    rows = [(category, verify_answer(answer, chunks)) for category, answer, chunks in cases()]
    drift = [v for cat, v in rows if cat == 'numerical_drift']
    mix = [v for cat, v in rows if cat == 'version_mix']
    abstain_true = sum(cat == 'unsupported_abstain' for cat, _ in rows)
    abstain_pred = sum(v.status == 'ABSTAIN' for _, v in rows)
    abstain_tp = sum(cat == 'unsupported_abstain' and v.status == 'ABSTAIN' for cat, v in rows)
    latencies = sorted(v.latency_ms for _, v in rows)
    metrics = {
        'Unsupported Anchor Detection Recall': ratio(sum(v.status == 'UNSUPPORTED_CLAIM' for v in drift), len(drift)),
        'Version-Mix Detection Recall': ratio(sum(v.status == 'CONFLICT' for v in mix), len(mix)),
        'Abstention Precision': ratio(abstain_tp, abstain_pred),
        'Abstention Recall': ratio(abstain_tp, abstain_true),
        'Latency p95 (ms)': round(latencies[int(0.95 * (len(latencies) - 1))], 4),
    }
    payload = {'seed': SEED, 'cases': len(rows), 'categories': {cat: 12 for cat in ('pass', 'numerical_drift', 'version_mix', 'stale_source', 'unsupported_abstain')}, 'metrics': metrics,
               'pass_accuracy': ratio(sum(v.status == 'PASS' for cat, v in rows if cat == 'pass'), 12),
               'stale_warning_recall': ratio(sum(bool(v.stale_warnings) for cat, v in rows if cat == 'stale_source'), 12)}
    Path(__file__).with_name('results.json').write_text(json.dumps(payload, indent=2) + '\n')
    print('| Metric | Value |\n|---|---:|')
    for key, value in metrics.items():
        print(f'| {key} | {value} |')
    print(f'| PASS accuracy | {payload["pass_accuracy"]} |')
    print(f'| Stale warning recall | {payload["stale_warning_recall"]} |')

if __name__ == '__main__':
    main()
