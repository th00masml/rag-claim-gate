import re
from datetime import date
from .models import Anchor

CITATION = re.compile(r'\[([\w:.-]+)\]')
DATE = re.compile(r'(?<!\w)(\d{4}-\d{2}-\d{2}|\d{2}[./]\d{2}[./]\d{4})(?!\w)')
CODE = re.compile(r'\b[A-Z]{2,}[A-Z0-9]*(?:[-_][A-Z0-9]+)+\b')
NUMBER = re.compile(r'(?<![\w.-])(?:[$€£]\s*)?\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d+)?%?|(?<![\w.-])(?:[$€£]\s*)?\d+(?:[.,]\d+)?%?')
ABBREVS = ('np.', 'art.', 'pkt.', 'e.g.')

def split_sentences(text: str) -> list[str]:
    protected = text
    for abbr in ABBREVS:
        protected = re.sub(re.escape(abbr), lambda m: m.group().replace('.', '\uE000'), protected, flags=re.I)
    protected = re.sub(r'(?<=\d)\.(?=\d)', '\uE000', protected)
    return [s.replace('\uE000', '.').strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ\[])|\n+', protected) if s.strip()]

def extract_citations(sentence: str) -> list[str]:
    return list(dict.fromkeys(CITATION.findall(sentence)))

def _normalize_number(raw: str) -> str:
    s = re.sub(r'[ $€£\u00a0]', '', raw)
    pct = s.endswith('%')
    s = s.rstrip('%')
    if ',' in s and '.' in s:
        decimal = ',' if s.rfind(',') > s.rfind('.') else '.'
        s = s.replace('.' if decimal == ',' else ',', '').replace(decimal, '.')
    else:
        s = s.replace(',', '.')
    try:
        from decimal import Decimal
        s = format(Decimal(s).normalize(), 'f')
    except Exception:
        pass
    return s + ('%' if pct else '')

def extract_anchors(text: str) -> list[Anchor]:
    found = []
    spans = []
    for match in DATE.finditer(text):
        raw = match.group()
        try:
            if '-' in raw:
                normalized = date.fromisoformat(raw).isoformat()
            else:
                d, m, y = re.split(r'[./]', raw)
                normalized = date(int(y), int(m), int(d)).isoformat()
        except ValueError:
            normalized = raw
        found.append((match.start(), Anchor('date', raw, normalized)))
        spans.append(match.span())
    for match in CODE.finditer(text):
        found.append((match.start(), Anchor('code', match.group(), match.group().upper())))
        spans.append(match.span())
    for match in NUMBER.finditer(text):
        if any(a <= match.start() < b for a, b in spans):
            continue
        found.append((match.start(), Anchor('number', match.group(), _normalize_number(match.group()))))
    return [anchor for _, anchor in sorted(found, key=lambda pair: pair[0])]
