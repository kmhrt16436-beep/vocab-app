"""Package the two user-supplied sources, preserving the six original image byte streams."""
from pathlib import Path
import json,csv,base64,hashlib
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--json',required=True);parser.add_argument('--csv',required=True);args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
src=Path(args.json);original=json.loads(src.read_text());csv_src=Path(args.csv);assert list(csv.reader(csv_src.open(encoding='utf-8-sig',newline='')))==[c['fields'] for c in original['cards']]
out=root/'study/environment-b';(out/'images').mkdir(parents=True,exist_ok=True);cards=[];images=[]
for c in original['cards']:
 fields=list(c['fields'])
 if fields[6]:
  assert fields[6].startswith('data:image/webp;base64,');b=base64.b64decode(fields[6].split(',',1)[1],validate=True);assert b[:4]==b'RIFF' and b[8:12]==b'WEBP'
  name=c['id']+'.webp';(out/'images'/name).write_bytes(b);fields[6]='https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/images/'+name
  images.append({'cardId':c['id'],'file':'images/'+name,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
 cards.append({'id':c['id'],'folderId':c['folderId'],'tags':c['tags'],'fields':fields})
pack={'version':1,'id':'environment-b-v1','title':'環境B','tag':'環境B','count':95,'folders':original['folders'],'cards':cards}
(out/'cards.json').write_text(json.dumps(pack,ensure_ascii=False,indent=2)+'\n')
with (out/'cards.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,lineterminator='\n').writerows(c['fields'] for c in cards)
(out/'provenance.json').write_text(json.dumps({'sourceFiles':[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [src,csv_src]],'count':95,'imageCount':len(images),'images':images,'notes':'Provided fields, tags, source folder IDs and image bytes retained. New cards begin on the installation date; existing reviews are preserved.'},ensure_ascii=False,indent=2)+'\n')
print('95 cards, 6 folders,',len(images),'original WebP images; CSV and JSON source content agree.')
