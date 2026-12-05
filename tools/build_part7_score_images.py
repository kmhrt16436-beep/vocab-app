"""Publish original generated pixels with per-card SVG view fragments."""
from pathlib import Path
import json,base64,struct,hashlib,html,csv
root=Path(__file__).resolve().parents[1]; folder=root/'study/english/part7-score-book'
p=json.loads((folder/'cards.json').read_text())
p['cards'][16]['fields'][4]="I'm pleased to be matched with an employee buddy."
p['cards'][16]['fields'][5]='世話役の従業員と組ませてもらえてうれしいです。'
p['cards'][7]['sourceChapters']=[None,7]
(folder/'cards.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n')
catalog=[]
for m in json.loads((folder/'generation.json').read_text()):
 blob=Path(m['path']).read_bytes(); w,h=struct.unpack('>II',blob[16:24]); assert w==h
 views=''.join(f'<view id="card-{n+1}" viewBox="{n%2*w/2:g} {n//2*h/2:g} {w/2:g} {h/2:g}"/>' for n in range(4))
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 {w} {h}"><title>Part 7 scene illustrations {m["sheet"]}</title>{views}<image width="{w}" height="{h}" href="data:image/png;base64,{base64.b64encode(blob).decode()}"/></svg>\n'
 (folder/f'images/sheet-{m["sheet"]:02}.svg').write_text(svg)
 catalog.append({'sheet':m['sheet'],'width':w,'height':h,'sha256':hashlib.sha256(blob).hexdigest(),'phrases':[c['fields'][0] for c in p['cards'] if c['sheet']==m['sheet']]})
(folder/'image-catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
with (folder/'cards.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,lineterminator='\n').writerows(c['fields'] for c in p['cards'])
articles=''.join(f'<article><img loading="lazy" src="images/sheet-{c["sheet"]:02}.svg#card-{c["view"]}" alt="{html.escape(c["fields"][0],quote=True)}"><h2>{html.escape(c["fields"][0])}</h2><p>{html.escape(c["fields"][1])}</p><p lang="en">{html.escape(c["fields"][4])}</p><p>{html.escape(c["fields"][5])}</p></article>' for c in p['cards'])
(folder/'illustrations.html').write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+p['title']+'</title><style>body{margin:0;padding:20px;background:#f3f4ee;color:#203c36;font:16px/1.6 system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}article{padding:16px;background:#fffefa;border-radius:14px;min-width:0}img{display:block;width:100%;aspect-ratio:1;object-fit:contain}h2{font-size:19px;overflow-wrap:anywhere}p{overflow-wrap:anywhere}a{color:#174d43}</style><h1>'+p['title']+' · 47枚</h1><p>記録した48表現から重複1件を統合。例文・イラストは独自に作成しています。</p><p><a href="../../../index.html?pack=part7-score-book">このタグでアプリに追加</a> · <a href="cards.csv">7列CSV</a></p><main>'+articles+'</main></html>')
print('Built 47 cards and 12 unchanged original image sheets.')
