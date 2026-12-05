"""Reviewed English example updates preserve private edits, images, IDs and review history."""
from pathlib import Path
import copy,csv,io,json,os,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
review=json.loads((ROOT/'study/english/scene-examples.json').read_text());root_rows=list(csv.reader((ROOT/'TOEIC_images.csv').open(encoding='utf-8-sig')));pack=json.loads((ROOT/'study/english/toeic9-part7/cards.json').read_text())
assert review['reviewedCards']==271 and review['changedCards']==183
all_rows=root_rows+[c['fields'] for c in pack['cards']];assert len(all_rows)==271
old_rows=copy.deepcopy(all_rows)
for i,r in enumerate(review['cards']):
 assert all_rows[i][0]==r['word'] and all_rows[i][6]==r['image']
 assert all_rows[i][4:6]==[r['example'],r['translation']]
 assert len(all_rows[i][4].split())<=10
 old_rows[i][4:6]=r['previous']
backend={};writes=[];errors=[]
API='https://scene-test.azurewebsites.net/api'
def cloud(route):
 path=route.request.url.split('https://test.supabase.co',1)[-1]
 if '/rest/v1/word_progress' in path or route.request.method=='GET':
  if route.request.url.startswith(API):route.fulfill(json=backend if backend else None)
  else:route.fulfill(json=[backend] if backend else [])
  return
 data=route.request.post_data_json
 if data['expected_revision']!=backend.get('revision',0):route.fulfill(status=409,json={'code':'40001'});return
 backend.update(revision=data['expected_revision']+1,payload=data['new_payload']);writes.append(copy.deepcopy(backend));route.fulfill(json={'revision':backend['revision']})
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 context=browser.new_context();context.route('https://scenes.test/**',lambda r:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text()));context.route('https://test.supabase.co/**',cloud);context.route(API+'/**',cloud)
 p=context.new_page();p.on('pageerror',lambda error:errors.append(str(error)));p.goto('https://scenes.test/')
 raw=p.evaluate('''rows=>{
  const x=initial();x.cards=rows.map((fields,i)=>{fields[3]=annotateRelatedWords(fields[3]);const c=card(fields);c.id='existing-'+i;c.tags=['自分のタグ'];c.stage=3;c.due=after(6);c.memory={lastReviewed:shiftDate(today(),-1),stability:8,difficulty:.4,reviews:8,successes:7,lapses:1,streak:2,scheduledDays:7,estimated:false};return c});
  for(const [id,index,field,value] of [['custom-example',1,4,'My own example.'],['custom-translation',1,5,'自分で書いた和訳'],['custom-image',1,6,'card-image:'+'a'.repeat(64)]]){const c=JSON.parse(JSON.stringify(x.cards[index]));c.id=id;c.fields[field]=value;x.cards.push(c)}
  x.folders.push({id:'other-subject',name:'熱・空気',kind:'general',deleted:false});const other=JSON.parse(JSON.stringify(x.cards[1]));other.id='general';other.folderId='other-subject';x.cards.push(other);
  x.session={date:today(),queue:[{id:x.cards[1].id,retry:true}],done:12,doneByFolder:{english:12},reviewCounts:{[x.cards[1].id]:1}};
  localStorage.setItem(KEY,JSON.stringify(x));return x;
 }''',old_rows)
 assert p.evaluate('x=>englishSceneExamplesPending(x)',raw)
 p.reload();actual=p.evaluate('state');expected=copy.deepcopy(raw)
 for i,r in enumerate(review['cards']):expected['cards'][i]['fields'][4:6]=[r['example'],r['translation']]
 assert actual==expected,'only English example and translation pairs may change'
 assert not p.evaluate('x=>englishSceneExamplesPending(x)',actual)
 p.reload();assert p.evaluate('state')==actual
 print('PASS: 271 reviewed English cards, 183 exact updates, 10-word limit; custom examples/translations/private images/general subjects/history/IDs/tags/session preserved; reload idempotent')
 # A previously published picture URL with a cache query still refers to the same illustration.
 value=copy.deepcopy(raw);value['cards'][1]['fields'][6]+='?v=scene-20261114'
 assert p.evaluate('x=>validate(x).cards[1].fields[4]',value)==review['cards'][1]['example']
 # Re-importing old and updated CSVs must not make duplicate cards or lose progress.
 p.evaluate('state=initial();state.cards=[];state.session.queue=[];persist();render()');p.locator('[data-tab=data]').click()
 for rows in [old_rows,all_rows]:
  stream=io.StringIO();csv.writer(stream).writerows(rows);p.locator('#csv').fill(stream.getvalue());p.locator('#importCsv').click();assert p.evaluate('state.cards.length')==271
 print('PASS: old and corrected CSVs share the same cards without duplicate reviews')
 # Both data providers must save the normalized payload once, even if content comparison sees no other changes.
 for provider in ['supabase','azure']:
  cloud_raw=copy.deepcopy(raw);cloud_expected=copy.deepcopy(expected)
  for value in [cloud_raw,cloud_expected]:next(c for c in value['cards'] if c['id']=='custom-image')['fields'][6]='https://example.test/my-private-picture.png'
  backend.clear();writes.clear();backend.update(revision=12,payload=cloud_raw)
  p.evaluate('''([provider,api])=>{cloudReady=false;cloudAuth=null;cloudRevision=0;cloudBase='';activeStorageKey=KEY;state=initial();state.cards=[];state.session.queue=[];localStorage.removeItem(cloudLocalKey(provider));cloudConfig={url:'https://test.supabase.co',key:'sb_publishable_test_public_key_12345'};cloudDataUrl=provider==='azure'?api:'';return loginCloud({access_token:provider,refresh_token:provider+'-refresh',user:{id:provider,email:'test@example.com'}})}''',[provider,API]);p.wait_for_function('cloudReady&&!cloudBusy')
  assert len(writes)==1 and backend['payload']==cloud_expected,(provider,len(writes),p.locator('#cloudStatus').text_content())
  for _ in range(2):p.evaluate('syncCloud()');p.wait_for_function('!cloudBusy')
  assert len(writes)==1
 print('PASS: Supabase and Azure upgrade old cloud examples once, preserve complete study history, and avoid repeated writes')
 assert not errors,errors;browser.close()
