"""Install the opt-in phrase pack without affecting ordinary visits."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'index.html';s=p.read_text()
runtime=(ROOT/'tools/part7_score_pack_runtime.js').read_text()
block='// BEGIN PART7_SCORE_PACK\n'+runtime+'\n// END PART7_SCORE_PACK\n'
if '// BEGIN PART7_SCORE_PACK' in s:
 s,n=re.subn(r'// BEGIN PART7_SCORE_PACK\n.*?// END PART7_SCORE_PACK\n',lambda _:block,s,flags=re.S);assert n==1
else:
 assert '// BEGIN TOEIC9_PACK' in s;s=s.replace('// BEGIN TOEIC9_PACK',block+'// BEGIN TOEIC9_PACK',1)
if 'id="scorePackPanel"' not in s:
 html='<div id="scorePackPanel" class="panel" hidden><h2>Part7を全部読んでスコアを稼ぐ本 · 47枚</h2><p>英語内に同名タグで追加します。重複する表現は1枚にまとめ、既存カードの内容・画像・復習履歴を引き継ぎます。</p><p id="scorePackStatus" role="status"></p><button id="scorePackStudy" class="primary" hidden>このタグを学習する</button><button id="scorePackBackup">追加前のデータをJSONで保存</button></div>'
 s=s.replace('<section id="data" hidden>','<section id="data" hidden>'+html,1)
p.write_text(s)
print('Installed opt-in Part 7 phrase pack.')
