from pathlib import Path
import re
r=Path(__file__).resolve().parents[1];p=r/'index.html';s=p.read_text();block='// BEGIN ENVIRONMENT_B_PACK\n'+(r/'tools/environment_b_pack_runtime.js').read_text()+'\n// END ENVIRONMENT_B_PACK\n'
layout='// BEGIN ENVIRONMENT_B_LAYOUT\n'+(r/'tools/environment_b_layout_runtime.js').read_text()+'\n// END ENVIRONMENT_B_LAYOUT\n'
if '// BEGIN ENVIRONMENT_B_LAYOUT' in s:s,n=re.subn(r'// BEGIN ENVIRONMENT_B_LAYOUT\n.*?// END ENVIRONMENT_B_LAYOUT\n',lambda _:layout,s,flags=re.S);assert n==1
else:s=s.replace('function validate(raw){',layout+'function validate(raw){',1)
if '// BEGIN ENVIRONMENT_B_PACK' in s:s,n=re.subn(r'// BEGIN ENVIRONMENT_B_PACK\n.*?// END ENVIRONMENT_B_PACK\n',lambda _:block,s,flags=re.S);assert n==1
else:s=s.replace('// BEGIN PART7_SCORE_PACK',block+'// BEGIN PART7_SCORE_PACK',1)
if 'id="environmentBPanel"' not in s:
 panel='<div id="environmentBPanel" class="panel"><h2>環境B · 95枚</h2><p>給水・給湯・排水・排水処理・衛生器具・消火の6単元を「環境B」フォルダにまとめ、単元タグで分類します。最優先・復習の分類と添付の図6枚を含みます。</p><button id="environmentBAdd" class="primary">「環境B」フォルダを追加する</button><p id="environmentBStatus" role="status"></p><button id="environmentBStudy" class="primary" hidden>「環境B」を学習する</button><button id="environmentBBackup">追加前のデータをJSONで保存</button></div>'
 s=s.replace('<section id="data" hidden>','<section id="data" hidden>'+panel,1)
p.write_text(s)
p=r/'tools/toeic9_pack_runtime.js';s=p.read_text()
if "get('pack')==='environment-b'" not in s:s=s.replace('async function installRequestedToeic9Pack(){',"async function installRequestedToeic9Pack(){\n if(new URLSearchParams(location.search).get('pack')==='environment-b')return installRequestedEnvironmentBPack();",1)
p.write_text(s)
