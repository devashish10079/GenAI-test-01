"""Run with python test_web.py while web.py is running."""
import json
from pathlib import Path
from urllib.request import urlopen

base = 'http://127.0.0.1:8000'
assert b'Ask the X9 manual' in urlopen(base).read()
questions = json.load(urlopen(base + '/questions'))
expected = json.loads(Path(__file__).with_name('results.json').read_text())
assert len(questions) == len(expected) == 5
for i, (sample, row) in enumerate(zip(questions, expected), 1):
    assert sample['question'] == row['question']
    result = json.load(urlopen(base + '/ask', data=row['question'].encode()))
    assert result == {k: row[k] for k in ('answer', 'sources')}, result
    print('PASS', i, result)
