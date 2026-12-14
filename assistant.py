"""Local extractive RAG for the assigned X9 manual."""
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import chromadb
from chromadb.config import Settings
import pymupdf
from sklearn.feature_extraction.text import HashingVectorizer, ENGLISH_STOP_WORDS

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'aerovantage_x9_drone_manual_50p.pdf'
DIGEST = '231ddba4668ab657db79b9a992c1d0fe70036296989c2e128356d37d807114eb'
INDEX = 'x9-v1-' + DIGEST[:16]
STOP = ENGLISH_STOP_WORDS.union('aerovantage x9 does used indicate indicates pattern'.split())
NUMBERS = dict(zip('zero one two three four five six seven eight nine'.split(), '0123456789'))


def tokens(text):
    for word in re.findall(r'[a-z0-9_]+(?:\.\d+)?', text.lower()):
        if word in NUMBERS:
            yield NUMBERS[word]
        elif word not in STOP:
            yield word[:-1] if len(word) > 4 and word.endswith('s') else word


encoder = HashingVectorizer(analyzer=tokens, n_features=4096, alternate_sign=False)


def chunks():
    with pymupdf.open(PDF) as doc:
        for page in doc:
            body = page.get_text().split('========')[-1].strip('= \n')
            body = re.split(r'Operational Compliance Note|Page \d+ of 50 \|', body)[0]
            parts = re.split(r'(?m)^(?=- |\d+\. )', body)
            # Give adjacent records one shared unit of context.
            units = []
            for part in parts:
                lines = part.strip().splitlines()
                if lines and lines[0].startswith('SECTION '):
                    units.append(lines.pop(0))
                if lines:
                    units.append(' '.join(' '.join(lines).split()))
            for i, unit in enumerate(units):
                yield f'p{page.number+1}-{i}', ' '.join(units[max(0,i-1):i+1]), {
                    'page': page.number+1, 'focus': unit
                }


@lru_cache(maxsize=1)
def collection():
    if hashlib.sha256(PDF.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Expected the original assigned AeroVantage PDF.')
    client = chromadb.PersistentClient(path=str(ROOT / '.x9'),
                                       settings=Settings(anonymized_telemetry=False))
    db = client.get_or_create_collection(INDEX, embedding_function=None,
                                         metadata={'hnsw:space': 'cosine'})
    if not db.count():
        ids, docs, meta = zip(*chunks())
        db.add(ids=list(ids), documents=list(docs), metadatas=list(meta),
               embeddings=encoder.transform(docs).toarray().astype('float32'))
    return db


def answer(question: str) -> dict:
    """Return one supported extract with a one-based PDF page, or abstain."""
    missing = {'answer': '[not found]', 'sources': []}
    terms = set(tokens(question))
    if not terms:
        return missing
    hits = collection().query(query_embeddings=encoder.transform([question]).toarray(),
                              n_results=12, include=['metadatas', 'distances'])
    numbers = {t for t in terms if t[0].isdigit()}
    best, result = 0, missing
    for meta, distance in zip(hits['metadatas'][0], hits['distances'][0]):
        unit = meta['focus'].removeprefix('- ')
        if distance > 0.78 or unit.startswith('SECTION '):
            continue
        words = set(tokens(unit))
        overlap = len(terms & words)
        if overlap < 2 or overlap / len(terms) < 0.55 or not numbers <= words:
            continue
        score = overlap / len(terms) + (1 - distance) * 0.2
        if score > best:
            best = score
            sentences = re.split(r"(?<=\.)\s+", unit)
            extract = max(sentences, key=lambda s: len(terms.intersection(tokens(s))))
            result = {'answer': extract, 'sources': [meta['page']]}
    return result


if __name__ == '__main__':
    print(json.dumps(answer(' '.join(sys.argv[1:])), ensure_ascii=False))
