"""Migrate existing six-folder data to one folder without resetting learning."""
from pathlib import Path
import json,copy,os,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];BASE='https://envb-layout.test/';pack={'folders':[], 'cards':[]};errors=[]
# Synthetic fixtures: user-supplied textbook material is never committed.
for n,(unit,count) in enumerate([('給水設備',26),('給湯設備',6),('排水設備',23),('排水処理設備',15),('衛生器具設備',8),('消火設備',17)],1):
 folder='envb'+str(n);pack['folders'].append({'id':folder,'name':'環境B・'+unit,'kind':'general','deleted':False})
 for _ in range(count):
  i=len(pack['cards']);pack['cards'].append({'id':f'envb26-{i:03}','folderId':folder,'tags':['環境B',unit],'fields':[f'確認問題 {i}',f'答え {i}','','','','','']})
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox']);ctx=b.new_context(viewport={'width':390,'height':744});ctx.route(BASE+'**',lambda r:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text()));p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE)
 p.evaluate('window.sourcePack='+json.dumps(pack,ensure_ascii=False))
 before=p.evaluate("""()=>{const x=initial();x.session.queue=x.cards.map(c=>({id:c.id,retry:false}));x.folders.push(...sourcePack.folders);for(const row of sourcePack.cards){const c=card([...row.fields],row.folderId);c.id=row.id;c.tags=[...row.tags,'自分のタグ'];c.tagPresets=['environment-b-v1'];x.cards.push(c);x.session.queue.push({id:c.id,retry:false})}const c=x.cards.find(c=>c.id==='envb26-000');c.fields[3]='自分のメモ';updateMemory(c,true,false);x.session.queue=x.session.queue.filter(q=>q.id!==c.id);x.session.reviewCounts[c.id]=1;x.session.done=1;x.session.doneByFolder.envb1=1;x.learningHistory=collectLearningHistory(x);localStorage.setItem(KEY,JSON.stringify(x));localStorage.setItem(FOLDER_VIEW_KEY,'envb1');localStorage.setItem(TAG_VIEW_KEY,'環境B');return x}""")
 p.reload();after=p.evaluate('state');folder=next(f for f in after['folders'] if f['name']=='環境B' and not f['deleted']);target=folder['id']
 env=[c for c in after['cards'] if c['id'].startswith('envb26-')];assert len(env)==95 and all(c['folderId']==target for c in env)
 assert all('環境B' not in c['tags'] and '自分のタグ' in c['tags'] for c in env)
 assert len([f for f in after['folders'] if not f['deleted'] and f['name'].startswith('環境B・')])==0
 original={c['id']:c for c in before['cards']}
 for c in after['cards']:
  for key in ['id','fields','memory','due','stage']:assert c[key]==original[c['id']][key],(c['id'],key)
 assert after['learningHistory']==before['learningHistory']
 assert sorted((q['id'],q['retry']) for q in after['session']['queue'])==sorted((q['id'],q['retry']) for q in before['session']['queue'])
 assert after['session']['done']==1 and after['session']['doneByFolder'][target]==1
 assert p.locator('#folderSelect').input_value()==target and p.locator('#tagSelect').input_value()==''
 assert p.evaluate("JSON.parse(localStorage.getItem(KEY+':before-environment-b-layout'))")==before
 for unit,total in [('給水設備',26),('給湯設備',6),('排水設備',23),('排水処理設備',15),('衛生器具設備',8),('消火設備',17)]:
  p.locator('#tagSelect').select_option(unit);assert p.evaluate('selectedCards().length')==total
 p.locator('#tagSelect').select_option('');snapshot=p.evaluate('syncString(state)');p.evaluate('persist()');p.reload();assert p.evaluate('syncString(state)')==snapshot
 # A cloud payload from an older PC is normalized and merged to the same layout.
 merged=p.evaluate('x=>mergeStudyData(x[0],x[1],x[2])',[after,before,before]);assert len([f for f in merged['folders'] if not f['deleted'] and f['name']=='環境B'])==1
 assert all(c['folderId']==target for c in merged['cards'] if c['id'].startswith('envb26-'))
 assert p.evaluate('x=>environmentBLayoutPending(x)',before) and not p.evaluate('x=>environmentBLayoutPending(x)',after)
 # Existing notes, other subjects, and unrelated ID collisions are protected.
 collision=copy.deepcopy(before);collision['folders'].append({'id':'environment-b','name':'別科目','kind':'general','deleted':False})
 out=p.evaluate('x=>validate(x)',collision);new=next(f for f in out['folders'] if f['name']=='環境B' and not f['deleted']);assert new['id']!='environment-b'
 assert next(f for f in out['folders'] if f['id']=='environment-b')['name']=='別科目'
 # Ordinary English-only accounts are untouched; migration runs once and does not force later edits.
 clean=p.evaluate('initial()');assert p.evaluate('x=>validate(x)',clean)==clean
 p.evaluate("const c=state.cards.find(c=>c.id==='envb26-001');c.tags=c.tags.filter(t=>t!=='給水設備');persist()")
 p.reload();assert not p.evaluate("state.cards.find(c=>c.id==='envb26-001').tags.includes('給水設備')")
 p.locator('[data-tab=cards]').click();p.screenshot(path='/tmp/environment-b-layout-mobile.png')
 assert not errors,errors;b.close()
 print('PASS: automatic six-to-one migration; six unit tags; review/queue/history/text/images preserved; owner backup; old-cloud convergence; collisions and unrelated data protected; one-time migration respects later edits.')
