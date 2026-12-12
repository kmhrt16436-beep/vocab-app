"""English IPA covers published cards, respects meanings, works offline and preserves data."""
from pathlib import Path
import json,csv,os,shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];BASE='https://ipa.test/';fetches=[];errors=[]
rows=list(csv.reader((ROOT/'TOEIC_images.csv').read_text(encoding='utf-8-sig').splitlines()))
for pack in ['toeic9-part7','part7-score-book']:rows += [c['fields'] for c in json.loads((ROOT/f'study/english/{pack}/cards.json').read_text())['cards']]
full=json.loads((ROOT/'study/english/pronunciation/cmudict-ipa.json').read_text())
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':390,'height':744})
 def serve(r):
  path=urlsplit(r.request.url).path
  if path.endswith('cmudict-ipa.json'):fetches.append(r.request.url);r.fulfill(json=full)
  else:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text())
 ctx.route(BASE+'**',serve);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE)
 values=p.evaluate('rows=>rows.map(r=>({front:r[0],meaning:r[1],ipa:englishPronunciation(r[0],r[1]),sourceIpa:englishIpa(r[0],r[1])}))',rows)
 assert len(values)==318 and all(r['ipa'] for r in values),[r for r in values if not r['ipa']]
 assert not fetches
 assert all(not any(s in r['ipa'] for s in ['ɪ','ɛ','ʊ','ɹ','ɝ','ɚ','ɡ','tʃ','dʒ']) for r in values)
 assert p.evaluate("linkagePronunciation('ɝː ɚ ɪ ɛ ʊ ɹ aɪ aʊ eɪ ɔɪ oʊ tʃ dʒ')")=='əːr ər i e u r ai au ei ɔi ou ʧ ʤ'
 assert p.evaluate("englishPronunciation('accommodate')")=='əˈkɑːmədeit'
 assert p.evaluate("englishPronunciation('transfer','動）送金する')")=='ˈtrænsfəːr'
 (ROOT/'study/english/pronunciation/card-pronunciations.json').write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n')
 for word,meaning,expected in [('buffet','名）ビュッフェ形式の食事','bəˈfeɪ'),('transfer','動）送金する','ˈtrænsfɝː'),('record','名）記録','ˈɹɛkɚd'),('record','動）記録する','ɹɪˈkɔːɹd'),('lead','名）鉛','lɛd'),('read','動）読んだ（過去形）','ɹɛd')]:
  assert p.evaluate('x=>englishIpa(x[0],x[1])',[word,meaning])==expected
 assert '〈A〉' in p.evaluate("englishIpa('invite A to do')")
 assert '〈人〉' in p.evaluate("englishIpa('put 人 on hold')")
 assert '〈主語〉' in p.evaluate("englishIpa(\"I'd rather + 主語 + 過去形\")")
 before=p.evaluate('syncString(state)');p.locator('.front').click();assert p.locator('.card-heading .pronunciation').is_visible();assert p.evaluate('syncString(state)')==before
 assert p.locator('.grade .primary').is_visible()
 p.locator('[data-tab=cards]').click();assert p.locator('.list-item .pronunciation').count()==5
 # Unknown-to-starter English uses the one static dictionary; no words/tokens in requests.
 p.evaluate("()=>{const c=card(['unprecedented','形）前例のない','','','','','']);state.cards=[c];state.session.queue=[{id:c.id,retry:false}];tab('study')}")
 p.wait_for_function('fullIpaDictionary!==null');assert len(fetches)==1 and '?' not in fetches[0]
 assert 'ˈ' in p.locator('#studyContent .pronunciation').inner_text()
 for _ in range(3):p.evaluate('renderStudy()')
 assert len(fetches)==1
 # All published vocabulary remains available entirely offline from the embedded starter dictionary.
 ctx.set_offline(True)
 assert all(p.evaluate('rows=>rows.map(r=>englishIpa(r[0],r[1],IPA_STARTER))',rows))
 # General-subject cards never receive English pronunciation.
 p.evaluate("()=>{state.folders.push({id:'heat',name:'熱',kind:'general',deleted:false});const c=card(['thermal comfort','答え','','','','',''],'heat');state.cards=[c];state.session.queue=[{id:c.id,retry:false}];activeFolder='heat';render()}")
 assert p.locator('#studyContent .pronunciation').count()==0
 for v in [{'width':360,'height':640},{'width':1280,'height':900}]:
  p.set_viewport_size(v);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors;b.close()
 print('PASS: 318 IPA cards, meaning/POS distinctions, placeholders, front/back/list, no data/history changes, one private-free static request, offline starter coverage, general subjects excluded.')
