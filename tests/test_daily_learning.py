"""Daily unique words stay visible without column interruptions or extra sync writes."""
from pathlib import Path
import os,shutil,copy
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];BASE='https://daily.test/';errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 context=b.new_context(viewport={'width':390,'height':744})
 context.route(BASE+'**',lambda r:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text()))
 p=context.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE)
 assert p.locator('#todayLearned').inner_text()=='今日の学習：0語'
 assert p.locator('nav button').count()==3 and not p.get_by_role('button',name='コラム',exact=True).count()
 p.evaluate("""()=>{state=initial();state.cards=[];state.session.queue=[];state.settings.order='memory';for(let i=0;i<12;i++){const c=card(['word '+i,'意味','','','','','']);c.id='word-'+i;c.tags=['A','B'];state.cards.push(c);enqueue(c.id)}state.folders.push({id:'heat',name:'熱',kind:'general',deleted:false});const c=card(['熱伝導','答え','','','','',''],'heat');c.id='heat';state.cards.push(c);enqueue(c.id);persist();render()}""")
 # Wrong answers and their retry count as one word; answer reveal alone doesn't count.
 p.locator('.front').click();assert p.locator('#todayLearned').inner_text()=='今日の学習：0語'
 first=p.evaluate('studyItem().id');p.locator('.grade .negative').click()
 assert p.locator('#todayLearned').inner_text()=='今日の学習：1語'
 p.evaluate("id=>{const q=state.session.queue.find(q=>q.id===id);state.session.queue=[q,...state.session.queue.filter(x=>x!==q)];revealed=true;grade(true)}",first)
 assert p.locator('#todayLearned').inner_text()=='今日の学習：1語'
 assert p.evaluate('state.session.done')==2
 for _ in range(10):p.evaluate('revealed=true;grade(true)')
 assert p.locator('#todayLearned').inner_text()=='今日の学習：11語'
 assert not p.locator('dialog[open]').count()
 # This total covers all tags; switching filters cannot double-count the same card.
 p.locator('#tagSelect').select_option('A');assert p.locator('#todayLearned').inner_text()=='今日の学習：11語'
 p.locator('#tagSelect').select_option('B');assert p.locator('#todayLearned').inner_text()=='今日の学習：11語'
 before=p.evaluate('syncString(state)');p.reload();assert p.evaluate('syncString(state)')==before
 assert p.locator('#todayLearned').inner_text()=='今日の学習：11語'
 p.locator('#folderSelect').select_option('heat');p.locator('.front').click();p.locator('.grade .primary').click()
 assert p.locator('#todayLearned').inner_text()=='今日の学習：11語・1枚'
 # Reading merged sync state updates the total without modifying/writing study data.
 remote=p.evaluate("()=>{const x=JSON.parse(JSON.stringify(state));const c=x.cards.find(c=>c.folderId==='english'&&!x.session.reviewCounts[c.id]);x.session.reviewCounts[c.id]=1;c.memory.lastReviewed=today();return x}")
 p.evaluate('x=>applySyncedState(x)',remote)
 assert p.locator('#todayLearned').inner_text()=='今日の学習：12語・1枚'
 # Old clients may have lastReviewed but no per-card daily map.
 p.evaluate('state.session.reviewCounts={};render()')
 assert p.locator('#todayLearned').inner_text()=='今日の学習：12語・1枚'
 for viewport in [{'width':390,'height':744},{'width':1280,'height':900}]:
  p.set_viewport_size(viewport);assert p.locator('#todayLearned').is_visible()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 # A new local calendar day resets the count; the review history stays intact.
 history=p.evaluate('state.cards.map(c=>c.memory)');p.evaluate("today=()=> '2099-01-01';render()")
 assert p.locator('#todayLearned').inner_text()=='今日の学習：0語'
 assert p.evaluate('state.cards.map(c=>c.memory)')==history
 assert not errors,errors
 print('PASS: no column UI or ten-word interruption; unique daily words; retries, filters, reload, sync, legacy history, date rollover, phone/desktop.')
 b.close()
