"""Refresh the embedded daily-history helpers without changing app hooks."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1];p=root/'index.html';s=p.read_text()
block='// BEGIN LEARNING_HISTORY\n'+(root/'tools/learning_history_runtime.js').read_text()+'\n// END LEARNING_HISTORY'
s,n=re.subn(r'// BEGIN LEARNING_HISTORY\n.*?// END LEARNING_HISTORY',lambda _:block,s,flags=re.S)
assert n==1;p.write_text(s)
