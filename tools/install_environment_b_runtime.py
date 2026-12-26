"""Only the importer code is public. The private pack never enters the deployment tree."""
from pathlib import Path
import re
r=Path(__file__).resolve().parents[1];p=r/'index.html';s=p.read_text();block='// BEGIN ENVIRONMENT_B_PACK\n'+(r/'tools/environment_b_pack_runtime.js').read_text()+'\n// END ENVIRONMENT_B_PACK\n'
s,n=re.subn(r'// BEGIN ENVIRONMENT_B_PACK\n.*?// END ENVIRONMENT_B_PACK\n',lambda _:block,s,flags=re.S);assert n==1
panel='<div id="environmentBPanel" class="panel"><h2>環境B · 非公開で追加</h2><p>専用のJSONファイルを選ぶと、95枚のカードと教科書画像をログイン中のアカウントに保存します。同じアカウントの端末間で同期します。高画質版では、以前の教科書画像だけを更新し、メモ・タグ・復習履歴は引き継ぎます。</p><p id="environmentBIdentity" role="status"></p><input id="environmentBFile" type="file" accept="application/json,.json" hidden><button id="environmentBChoose" class="primary">非公開ファイルを選ぶ</button><p id="environmentBStatus" role="status"></p><button id="environmentBStudy" class="primary" hidden>「環境B」を学習する</button></div>'
s,n=re.subn(r'<div id="environmentBPanel".*?</div>',lambda _:panel,s,count=1,flags=re.S);assert n==1
p.write_text(s)
