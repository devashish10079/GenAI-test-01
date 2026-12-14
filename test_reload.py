"""Run after assess.py, in a new process."""
from unittest.mock import patch
import assistant
from assess import CASES

with patch.object(assistant, 'chunks', side_effect=AssertionError('Re-index attempted')):
    print('Persisted chunks:', assistant.collection().count())
    for question, _, pages in CASES:
        assert assistant.answer(question)['sources'] == pages
    assert assistant.answer('What is the critical auto-land voltage?')['sources'] == [29]
    assert assistant.answer('What is the camera resolution?') == {'answer': '[not found]', 'sources': []}
    assert assistant.answer('')['answer'] == '[not found]'
print('Reload and additional queries passed')
