from pathlib import Path
import re,json
r=Path(__file__).resolve().parents[1];p=r/'index.html';s=p.read_text();starter=json.loads((r/'study/english/pronunciation/starter-ipa.json').read_text())
block='// BEGIN ENGLISH_PRONUNCIATION\nconst IPA_STARTER='+json.dumps(starter,ensure_ascii=False,separators=(',',':'))+';\n'+(r/'tools/english_pronunciation_runtime.js').read_text()+'\n// END ENGLISH_PRONUNCIATION\n'
if '// BEGIN ENGLISH_PRONUNCIATION' in s:s,n=re.subn(r'// BEGIN ENGLISH_PRONUNCIATION\n.*?// END ENGLISH_PRONUNCIATION\n',lambda _:block,s,flags=re.S);assert n==1
else:s=s.replace('function renderStudy(){',block+'function renderStudy(){',1)
if 'appendPronunciation(front,c);' not in s:
 s=s.replace("front.onclick=()=>{if(syncDay())","appendPronunciation(front,c);front.onclick=()=>{if(syncDay())",1)
 s=s.replace("heading.append(el('h2','back-word',c.fields[0]));","heading.append(el('h2','back-word',c.fields[0]));appendPronunciation(heading,c);",1)
 s=s.replace("const chips=el('div','tag-chips');for(const name of c.tags)","appendPronunciation(info,c);const chips=el('div','tag-chips');for(const name of c.tags)",1)
if '.pronunciation{' not in s:s=s.replace('</style>','.pronunciation{display:block;font-family:"Noto Sans",Arial,sans-serif;font-size:17px;font-weight:400;line-height:1.5;color:var(--muted);overflow-wrap:anywhere;white-space:normal}.front .pronunciation{max-width:100%;margin-top:-10px}.card-heading .pronunciation{font-size:14px;margin:2px 0 6px}.list-item .pronunciation{font-size:14px;margin:4px 0}@media(max-width:899px){.front .pronunciation{font-size:15px}.card-heading .pronunciation{font-size:12px;line-height:1.3;margin:0}}\n</style>',1)
p.write_text(s)
