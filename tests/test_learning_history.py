"""Archive daily unique sets, retain evidence through review/deletion and merge devices."""
from pathlib import Path
import os,shutil,copy
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];BASE='https://history.test/';errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':390,'height':744});ctx.route(BASE+'**',lambda r:r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text()))
 p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE)
 p.evaluate("""()=>{today=()=> '2026-12-09';state=initial();state.cards=[];state.session.queue=[];for(let i=0;i<3;i++){const c=card(['word '+i,'訳','','','','','']);c.id='w'+i;state.cards.push(c);enqueue(c.id)}persist();render()}""")
 p.evaluate('revealed=true;grade(false)');first=p.evaluate('Object.keys(state.session.reviewCounts)[0]')
 p.evaluate("id=>{const q=state.session.queue.find(x=>x.id===id);state.session.queue=[q,...state.session.queue.filter(x=>x!==q)];revealed=true;grade(true)}",first)
 p.locator('[data-tab=history]').click()
 assert p.locator('.history-row strong').inner_text()=='1語'
 assert '復元分' in p.locator('.history-row').inner_text()
 # New-day reviews preserve yesterday and count each card once across days.
 p.evaluate("today=()=> '2026-12-10';render();tab('study')")
 p.evaluate("id=>{state.session.queue=[{id,retry:false}];revealed=true;grade(true)}",first)
 assert p.evaluate("state.learningHistory.days['2026-12-09'].words.length")==1
 assert p.evaluate("state.learningHistory.days['2026-12-10'].words.length")==1
 assert p.evaluate("state.learningHistory.days['2026-12-10'].partial") is False
 # Removing the studied card must not erase its archived counts.
 p.evaluate("id=>{state.cards=state.cards.filter(c=>c.id!==id);state.session.queue=[];persist();render()}",first)
 assert p.locator('#todayLearned').inner_text()=='今日の学習：1語'
 p.locator('[data-tab=history]').click();assert p.locator('.history-row').count()==2
 assert '2語（延べ）・2日' in p.locator('#historySummary').inner_text()
 saved=p.evaluate('state.learningHistory');p.reload();p.locator('[data-tab=history]').click();assert p.evaluate('state.learningHistory')==saved
 # Restore an older last-reviewed date only as a lower bound; estimated dates are excluded.
 restored=p.evaluate("""()=>{const x=initial();x.learningHistory=undefined;const a=x.cards[0],b=x.cards[1];a.memory.lastReviewed='2026-11-20';a.memory.estimated=false;b.memory.lastReviewed='2026-10-01';b.memory.estimated=true;return validate(x)}""")
 assert restored['learningHistory']['days']['2026-11-20']['partial'] is True
 assert '2026-10-01' not in restored['learningHistory']['days']
 # Never lose yesterday's session map when a legacy payload crosses midnight.
 old=copy.deepcopy(restored);old['session']['date']='2026-11-21';old['session']['reviewCounts']={old['cards'][2]['id']:2}
 normalized=p.evaluate('x=>normalizedSync(x)',old)
 assert len(normalized['learningHistory']['days']['2026-11-21']['words'])==1
 # Concurrent devices reviewing the same card converge to one, different cards to two.
 p.evaluate("today=()=> '2026-12-10'")
 base=p.evaluate('normalizedSync(initial())');ids=[c['id'] for c in base['cards'][:2]]
 left=copy.deepcopy(base);right=copy.deepcopy(base)
 def archive(x,day,word_ids):x['learningHistory']['days'][day]={'words':word_ids,'other':[],'partial':False}
 archive(left,'2026-12-09',[ids[0]]);archive(right,'2026-12-09',ids)
 merged=p.evaluate('x=>mergeStudyData(x[0],x[1],x[2])',[left,right,base])
 assert len(merged['learningHistory']['days']['2026-12-09']['words'])==2
 assert p.evaluate('x=>syncString(mergeStudyData(x,x))',merged)==p.evaluate('x=>syncString(x)',merged)
 # Newer archives survive an older client omitting the field and a deleted card.
 stale=copy.deepcopy(base);stale.pop('learningHistory');stale['cards']=[];stale['session']['queue']=[]
 again=p.evaluate('x=>mergeStudyData(x[0],x[1],x[2])',[merged,stale,base])
 assert again['learningHistory']['days']['2026-12-09']==merged['learningHistory']['days']['2026-12-09']
 # Alias IDs in duplicate datasets must not inflate the same day's count.
 alias=p.evaluate("""()=>{const x=initial(),c=x.cards[0];c.mergedIds=['old-copy'];x.learningHistory.days['2026-12-09']={words:[c.id,'old-copy'],other:[],partial:false};return validate(x)}""")
 assert len(alias['learningHistory']['days']['2026-12-09']['words'])==1
 # Show recovered months and keep a narrow mobile table readable.
 p.evaluate('x=>{state=x;render();tab("history")}',restored)
 p.locator('#historyMonth').select_option('2026-11');assert p.locator('.history-row time').inner_text()=='2026/11/20'
 for viewport in [{'width':360,'height':640},{'width':1280,'height':900}]:
  p.set_viewport_size(viewport);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors
 print('PASS: daily archive, retries, midnight, deletion, reload, lower-bound recovery, estimated-date exclusion, legacy sessions, concurrent merge, old clients, aliases, month selector and mobile layout.')
 b.close()
