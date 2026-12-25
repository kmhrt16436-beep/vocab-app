"""Import the uploaded 95-card set without replacing personal cards or progress."""
from pathlib import Path
from urllib.parse import urlsplit
import json,csv,hashlib,copy,os,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];BASE='https://environment-b.test/';pack=json.loads((ROOT/'study/environment-b/cards.json').read_text());errors=[];fetches=[];backend={};writes=[]
assert len(pack['cards'])==95 and len(pack['folders'])==6
assert list(csv.reader((ROOT/'study/environment-b/cards.csv').open(encoding='utf-8-sig',newline='')))==[c['fields'] for c in pack['cards']]
meta=json.loads((ROOT/'study/environment-b/provenance.json').read_text());assert len(meta['images'])==6
for img in meta['images']:assert hashlib.sha256((ROOT/'study/environment-b'/img['file']).read_bytes()).hexdigest()==img['sha256']
def app(r):
 path=urlsplit(r.request.url).path
 if path.endswith('cards.json'):fetches.append(path);r.fulfill(json=pack)
 elif path.endswith('.webp'):r.fulfill(path=ROOT/'study/environment-b/images'/path.rsplit('/',1)[-1])
 else:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text())
def cloud(r):
 path=urlsplit(r.request.url).path
 if path=='/rest/v1/word_progress':r.fulfill(json=[backend] if backend else []);return
 if path=='/rest/v1/rpc/save_word_progress':
  body=r.request.post_data_json
  if body['expected_revision']!=backend.get('revision',0):r.fulfill(status=409,json={'code':'40001'});return
  backend.update(revision=body['expected_revision']+1,payload=body['new_payload']);writes.append(copy.deepcopy(backend));r.fulfill(json={'revision':backend['revision']});return
 raise AssertionError(path)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 def page():
  ctx=b.new_context(viewport={'width':390,'height':744});ctx.route(BASE+'**',app);ctx.route('https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/**',app);ctx.route('https://test.supabase.co/**',cloud);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));return p
 p=page();p.goto(BASE);assert p.evaluate('state.cards.length')==5 and not fetches
 p.evaluate('window.envPack='+json.dumps(pack,ensure_ascii=False))
 before=p.evaluate("""async()=>{state=initial();state.cards=[];state.session.queue=[];state.folders.push({id:'water-old',name:'以前の給水',kind:'general',deleted:false},{id:'envb2',name:'既存の別教科',kind:'general',deleted:false});const c=card([...envPack.cards[0].fields],'water-old');c.id='my-water';c.fields[3]='自分のメモ';c.tags=['大切'];c.stage=3;c.due=after(8);c.memory={lastReviewed:today(),stability:9,difficulty:.4,reviews:5,successes:4,lapses:1,streak:2,scheduledDays:9,estimated:false};const canvas=document.createElement('canvas');canvas.width=16;canvas.height=16;c.fields[6]=await putCardImage(await new Promise(r=>canvas.toBlob(r)),imageOwner());state.cards.push(c);const english=card([...envPack.cards[0].fields]);english.id='english-same-front';english.due=after(8);state.cards.push(english);const other=card(['別のカード','答え','','','','','']);other.id='other';other.due=after(8);state.cards.push(other);persist();return JSON.parse(JSON.stringify(state))}""")
 p.goto(BASE+'?pack=environment-b');p.wait_for_function("!environmentBPackBusy&&!location.search.includes('pack=')&&state.cards.length===97")
 result=p.evaluate('state');c=next(c for c in result['cards'] if c['id']=='my-water' or 'my-water' in c['mergedIds']);old=before['cards'][0]
 for key in ['fields','memory','stage','due']:assert c[key]==old[key],key
 assert set(c['tags'])=={'最優先','給水設備','大切'} and 'envb26-000' in [c['id'],*c['mergedIds']]
 assert [c for c in result['cards'] if c['id'] in ['english-same-front','other']]==before['cards'][1:]
 assert result['learningHistory']==p.evaluate('x=>normalizeLearningHistory(x,state.cards)',before['learningHistory'])
 assert len([c for c in result['cards'] if 'environment-b-v1' in c['tagPresets']])==95
 assert all(c['due']==p.evaluate('today()') for c in result['cards'] if c['id'].startswith('envb26-') and 'my-water' not in c['mergedIds'])
 assert len(result['session']['queue'])==94
 assert sum(not f['deleted'] and f['kind']=='general' and f['name']=='環境B' for f in result['folders'])==1
 assert next(f for f in result['folders'] if f['id']=='envb2')['name']=='既存の別教科'
 assert p.locator('#tagSelect').input_value()=='' and p.locator('#folderSelect').input_value()==next(f['id'] for f in result['folders'] if f['name']=='環境B')
 assert p.evaluate("JSON.parse(localStorage.getItem(activeStorageKey+':before-pack:'+ENV_B_PACK_ID))")==before
 p.locator('#environmentBStudy').click();assert p.evaluate('selectedCards().length')==95
 assert p.locator('#studyContent .pronunciation').count()==0
 # Imported original image is large enough to open, with correct generic labels.
 p.evaluate("state.session.queue=[state.session.queue.find(q=>q.id==='envb26-010'),...state.session.queue.filter(q=>q.id!=='envb26-010')];revealed=true;renderStudy()")
 p.wait_for_function("document.querySelector('#studyContent .illustration')?.naturalWidth>0")
 assert p.locator('#studyContent .illustration').is_visible()
 for v in [{'width':390,'height':744},{'width':1280,'height':900}]:
  p.set_viewport_size(v);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 # Repeated links and the built-in Add button never overwrite later edits.
 p.evaluate("state.cards.find(c=>c.id==='envb26-001').fields[3]='追加後のメモ';persist()")
 snapshot=p.evaluate('syncString(state)');p.goto(BASE+'?pack=environment-b');p.wait_for_function("!environmentBPackBusy&&!location.search.includes('pack=')")
 assert p.evaluate('syncString(state)')==snapshot
 p.reload();assert p.evaluate('syncString(state)')==snapshot
 p.locator('[data-tab=data]').click();p.locator('#environmentBAdd').click();p.wait_for_function('!environmentBPackBusy');assert p.evaluate('syncString(state)')==snapshot
 # Authenticated cloud payload is loaded before import, then saved once.
 remote=copy.deepcopy(before);remote['cards'][0]['fields'][6]='自分の図';backend.update(revision=3,payload=remote)
 p2=page();p2.add_init_script("localStorage.setItem('daily-words-v1:cloud-config',JSON.stringify({url:'https://test.supabase.co',key:'sb_publishable_test_public_key_12345'}));localStorage.setItem('daily-words-v1:cloud-auth',JSON.stringify({access_token:'user-a',refresh_token:'refresh-a',user:{id:'user-a',email:'test@example.com'}}));")
 p2.goto(BASE+'?pack=environment-b');p2.wait_for_function("cloudReady&&!cloudBusy&&!environmentBPackBusy&&!location.search.includes('pack=')&&state.cards.length===97")
 assert sum('environment-b-v1' in c['tagPresets'] for c in backend['payload']['cards'])==95
 assert next(c for c in backend['payload']['cards'] if c['id']=='my-water' or 'my-water' in c['mergedIds'])['memory']==old['memory']
 count=len(writes);p2.evaluate('clearTimeout(cloudTimer);syncCloud()');assert len(writes)==count
 # Account switch during download must stop safely without copying data.
 p3=page();p3.goto(BASE);p3.evaluate("window.delayedPack=null;window.fetch=()=>new Promise(r=>{window.releasePack=()=>r({ok:true,json:async()=>delayedPack})});history.replaceState(null,'','?pack=environment-b');void installRequestedEnvironmentBPack()")
 p3.evaluate('delayedPack='+json.dumps(pack,ensure_ascii=False));p3.evaluate("activeStorageKey=KEY+':account:other';cloudEpoch++;releasePack()");p3.wait_for_function('!environmentBPackBusy')
 assert p3.evaluate('state.cards.length')==5
 assert 'アカウントが変わった' in p3.locator('#environmentBStatus').inner_text()
 assert not errors,errors;b.close()
 print('PASS: 95 original cards, six image hashes, single folder/unit tags, category/priority tags, today scheduling, existing notes/photos/history retained, no English changes, ID conflicts safe, repeat/Add idempotence, cloud save once, account isolation, mobile/desktop images.')
