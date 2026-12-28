"""Confirmed memo selections must preserve private cards and sync exactly once."""
from pathlib import Path
import copy,json,os,shutil
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1];BASE='https://envb-exam.test/'
CORE={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,26,
32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,55,56,57,58,
70,71,72,78,79,80,81,82,83,84,85,86,87}
OUTSIDE={20,24,25,69};backend={};writes=[];errors=[]

def cloud(route):
 path=route.request.url.split('https://test.supabase.co',1)[1]
 if path.startswith('/rest/v1/word_progress'):
  route.fulfill(json=[backend] if backend else []);return
 if path=='/rest/v1/rpc/save_word_progress':
  body=route.request.post_data_json
  if body['expected_revision']!=backend.get('revision',0):route.fulfill(status=409,json={'code':'40001'});return
  backend.update(revision=body['expected_revision']+1,payload=body['new_payload']);writes.append(copy.deepcopy(backend));route.fulfill(json={'revision':backend['revision']});return
 raise AssertionError(path)

def without_tags(value):
 value=copy.deepcopy(value)
 for c in value['cards']:c.pop('tags',None);c.pop('tagPresets',None)
 return value

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':744});ctx.route(BASE+'**',lambda r:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text()));ctx.route('https://test.supabase.co/**',cloud)
 p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE)
 before=p.evaluate("""()=>{
 const x=initial();x.cards=[];x.folders.push({id:'environment-b',name:'環境B',kind:'general',deleted:false});
 for(let n=0;n<95;n++){
  const c=card(['合成問題 '+n,'合成回答 '+n,'','自分のメモ','','','card-image:'+'a'.repeat(64)],'environment-b');
  c.id='envb26-'+String(n).padStart(3,'0');c.tags=['既存の単元タグ','独自タグ','テスト用'];
  c.tagPresets=['environment-b-v1','environment-b-layout-v2','environment-b-private-textbook-v1:images-v2'];
  c.imageSource={image:c.fields[6],text:'合成資料の出典'};c.stage=3;c.due=after(5);
  c.memory={lastReviewed:shiftDate(today(),-2),stability:7,difficulty:.4,reviews:5,successes:4,lapses:1,streak:2,scheduledDays:7,estimated:false};x.cards.push(c);
 }
 x.session.queue=[{id:x.cards[69].id,retry:true}];x.session.done=7;x.session.doneByFolder={'environment-b':7};
 x.learningHistory=collectLearningHistory(x);localStorage.setItem(KEY,JSON.stringify(x));return x;
 }""")
 assert p.evaluate('x=>environmentBExamPresetPending(x)',before)
 p.reload();after=p.evaluate('state')
 assert without_tags(after)==without_tags(before)
 selected=lambda value,tag:{int(c['id'][-3:]) for c in value['cards'] if tag in c['tags']}
 assert selected(after,'テスト用')==CORE
 assert selected(after,'試験範囲')==set(range(95))-OUTSIDE
 assert selected(after,'計算補助')=={24} and selected(after,'出題未確定')=={25}
 assert all({'独自タグ','既存の単元タグ'}<=set(c['tags']) for c in after['cards'])
 assert p.evaluate("JSON.parse(localStorage.getItem(KEY+':before-environment-b-exam-memo'))")==before
 assert not p.evaluate('x=>environmentBExamPresetPending(x)',after)
 p.locator('#folderSelect').select_option('environment-b')
 for tag,count in [('テスト用',54),('試験範囲',91),('出題未確定',1),('計算補助',1)]:
  p.locator('#tagSelect').select_option(tag);assert p.evaluate('selectedCards().length')==count
 p.reload();assert p.evaluate('state')==after
 # A stale payload cannot restore the excluded items, and no cards or reviews are duplicated.
 merged=p.evaluate('x=>mergeStudyData(x[0],x[1],x[1])',[after,before])
 assert len(merged['cards'])==95 and selected(merged,'テスト用')==CORE
 assert selected(merged,'試験範囲')==set(range(95))-OUTSIDE
 p.evaluate("for(const c of state.cards)c.tags=c.tags.filter(t=>!['テスト用','試験範囲','出題未確定','計算補助'].includes(t));persist()")
 removed=p.evaluate('state');p.reload();assert p.evaluate('state')==removed
 assert p.evaluate('x=>validate(x)',removed)==removed
 aliases=copy.deepcopy(before);aliases['cards'][26]['id']='original-private-card';aliases['cards'][26]['mergedIds']=['envb26-026']
 alias_result=p.evaluate('x=>validate(x)',aliases)
 assert 'テスト用' in alias_result['cards'][26]['tags']
 clean=p.evaluate("()=>{const x=initial();x.cards[0].id='envb26-069';return x}")
 assert p.evaluate('x=>validate(x)',clean)==clean
 assert not p.evaluate('x=>environmentBExamPresetPending(x)',clean)
 print('PASS: memo-only 54 core / 91 in-scope; 4 exclusions; uncertainty separated; private images, notes, all 95 cards and history unchanged; backup, aliases, manual edits and old-cloud convergence')
 # A cloud-only v4 account must persist the classification once, rather than render only locally.
 cloud_before=copy.deepcopy(before)
 for c in cloud_before['cards']:c['fields'][6]='';c.pop('imageSource',None)
 backend.update(revision=1,payload=cloud_before)
 p.evaluate("state=initial();state.cards=[];state.session.queue=[];cloudConfig={url:'https://test.supabase.co',key:'sb_publishable_test_public_key_12345'};loginCloud({access_token:'user-a',refresh_token:'refresh-a',user:{id:'user-a',email:'test@example.com'}})")
 p.wait_for_function('cloudReady&&!cloudBusy')
 assert writes and selected(backend['payload'],'テスト用')==CORE
 assert selected(backend['payload'],'試験範囲')==set(range(95))-OUTSIDE
 saved=p.evaluate("JSON.parse(localStorage.getItem(cloudLocalKey('user-a')+':before-environment-b-exam-memo'))")
 assert saved==cloud_before
 count=len(writes)
 for _ in range(3):p.evaluate('clearTimeout(cloudTimer);syncCloud()')
 assert len(writes)==count
 p.evaluate("state.cards.find(c=>c.id==='envb26-000').tags=state.cards.find(c=>c.id==='envb26-000').tags.filter(t=>t!=='テスト用');persist();clearTimeout(cloudTimer);syncCloud()")
 assert 0 not in selected(backend['payload'],'テスト用')
 assert not errors,errors
 browser.close()
 print('PASS: old v4 cloud account saves the memo classification once with account-specific backup; unchanged sync causes no repeat writes; manual removal syncs')
