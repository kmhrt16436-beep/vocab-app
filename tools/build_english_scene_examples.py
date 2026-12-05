"""Publish visually reviewed example/translation pairs; artwork and meanings stay unchanged."""
from pathlib import Path
import csv,html,io,json,re
ROOT=Path(__file__).resolve().parents[1]
review=json.loads((ROOT/'study/english/scene-examples.json').read_text())
assert len(review['cards'])==review['reviewedCards']==271
rows=list(csv.reader((ROOT/'TOEIC_images.csv').open(encoding='utf-8-sig')))
pack_path=ROOT/'study/english/toeic9-part7/cards.json'
pack=json.loads(pack_path.read_text())
for row in review['cards']:
    fields=rows[row['index']-1] if row['source']=='root' else pack['cards'][row['index']-1]['fields']
    assert fields[0]==row['word'] and fields[6]==row['image']
    assert [fields[4],fields[5]] in [row['previous'],[row['example'],row['translation']]]
    fields[4:6]=[row['example'],row['translation']]
    assert len(fields[4].split())<=10
with (ROOT/'TOEIC_images.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,lineterminator="\n").writerows(rows)
pack_path.write_text(json.dumps(pack,ensure_ascii=False,indent=2)+'\n')
with (pack_path.parent/'cards.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,lineterminator="\n").writerows(c['fields'] for c in pack['cards'])
# Keep the public picture galleries useful for reviewing the actual example next to its image.
gallery_path=ROOT/'illustrations.html';gallery=gallery_path.read_text()
for i,fields in enumerate(rows,1):
    pattern=r'(<small>'+f'{i:03}'+r'</small><h2>.*?</h2>)(?:<p lang="en">.*?</p><p>.*?</p>)?(</div>)'
    replacement=lambda m:m[1]+'<p lang="en">'+html.escape(fields[4])+'</p><p>'+html.escape(fields[5])+'</p>'+m[2]
    gallery,n=re.subn(pattern,replacement,gallery,flags=re.S);assert n==1,(i,n)
gallery_path.write_text(gallery)
gallery_path=pack_path.parent/'illustrations.html';gallery=gallery_path.read_text()
for row in review['cards']:
    if row['source']!='official' or not row['changed']:continue
    old='<p lang="en">'+html.escape(row['previous'][0])+'</p><p>'+html.escape(row['previous'][1])+'</p>'
    new='<p lang="en">'+html.escape(row['example'])+'</p><p>'+html.escape(row['translation'])+'</p>'
    assert old in gallery or new in gallery,row['word']
    gallery=gallery.replace(old,new)
gallery_path.write_text(gallery)
updates=[[r['word'],r['image'],*r['previous'],r['example'],r['translation']] for r in review['cards'] if r['changed']]
assert len(updates)==review['changedCards']
block='// BEGIN ENGLISH_SCENE_EXAMPLES\nconst ENGLISH_SCENE_UPDATES='+json.dumps(updates,ensure_ascii=False,separators=(',',':'))+';\n'+(ROOT/'tools/english_scene_runtime.js').read_text()+'// END ENGLISH_SCENE_EXAMPLES\n'
p=ROOT/'index.html';source=p.read_text()
if '// BEGIN ENGLISH_SCENE_EXAMPLES' in source:
    source,n=re.subn(r'// BEGIN ENGLISH_SCENE_EXAMPLES\n.*?// END ENGLISH_SCENE_EXAMPLES\n',lambda _:block,source,flags=re.S);assert n==1
else:
    source=source.replace('// END RELATED_WORD_POS\n','// END RELATED_WORD_POS\n'+block,1)
old="for(const c of cards)if(vocabulary.has(c.folderId))c.fields[3]=annotateRelatedWords(c.fields[3]);"
new="for(const c of cards)if(vocabulary.has(c.folderId)){c.fields[3]=annotateRelatedWords(c.fields[3]);alignEnglishSceneExample(c.fields)}"
assert old in source or new in source;source=source.replace(old,new)
old='||relatedWordPosPending(rows[0].payload)';new=old+'||englishSceneExamplesPending(rows[0].payload)'
if new not in source:assert old in source;source=source.replace(old,new,1)
p.write_text(source)
print(f'Reviewed {len(review["cards"])} English cards; published {len(updates)} aligned example pairs. Artwork unchanged.')
