"""Account-only file import, image ownership, review preservation, and cloud round-trip.

Fixtures are synthetic. An optional ENVIRONMENT_B_PRIVATE_PACK path checks a local
private artifact without copying its contents into the repository or deployment.
"""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from io import BytesIO
import base64, copy, hashlib, json, os, shutil
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://private-envb.test/'
backend, writes, errors, material_requests = {}, [], [], []
sync_control = {'hold_next_read': False, 'held': None, 'offline': set()}
pack = {'version': 1, 'type': 'environment-b-private-pack',
        'id': 'environment-b-private-textbook-v1', 'title': '環境B',
        'cards': [], 'images': {}}
for color in ['red', 'blue']:
    out = BytesIO()
    Image.new('RGB', (48, 64), color).save(out, format='WEBP', lossless=True)
    data = out.getvalue()
    pack['images'][hashlib.sha256(data).hexdigest()] = {
        'mime': 'image/webp', 'base64': base64.b64encode(data).decode()}
for unit, count in [('給水設備', 26), ('給湯設備', 6), ('排水設備', 23),
                    ('排水処理設備', 15), ('衛生器具設備', 8), ('消火設備', 17)]:
    for _ in range(count):
        i = len(pack['cards'])
        pack['cards'].append({'id': f'envb26-{i:03}', 'tags': [unit, '復習'],
                             'fields': [f'合成問題 {i}', f'答え {i}', '', '', '', '', ''],
                             'imageKey': list(pack['images'])[i % 2],
                             'caption': f'教科書 p.{i+1} · 関連箇所：合成テスト図'})
if os.environ.get('ENVIRONMENT_B_PRIVATE_PACK'):
    pack = json.loads(Path(os.environ['ENVIRONMENT_B_PRIVATE_PACK']).read_text())

assert not (ROOT / 'study/environment-b/cards.json').exists()
assert not list((ROOT / 'study/environment-b').rglob('*.webp'))
assert 'cards.json' not in (ROOT / 'service-worker.js').read_text()

def app(route):
    path = urlsplit(route.request.url).path
    if '/study/environment-b/' in path:
        material_requests.append(path)
        route.fulfill(status=404, body='not public')
    elif path.endswith('cmudict-ipa.json'):
        route.fulfill(json={})
    else:
        route.fulfill(content_type='text/html', body=(ROOT / 'index.html').read_text())

def cloud(route):
    owner = route.request.headers.get('authorization', '').removeprefix('Bearer ')
    path = urlsplit(route.request.url).path
    if path == '/rest/v1/word_progress':
        if sync_control['hold_next_read']:
            sync_control.update(hold_next_read=False, held=route)
            return
        if owner in sync_control['offline']:
            route.abort('failed')
            return
        rows = [backend[owner]] if owner in backend else []
        if parse_qs(urlsplit(route.request.url).query).get('select') == ['revision']:
            rows = [{'revision': row['revision']} for row in rows]
        route.fulfill(json=rows)
    elif path == '/rest/v1/rpc/save_word_progress':
        body = route.request.post_data_json
        revision = backend.get(owner, {}).get('revision', 0)
        if body['expected_revision'] != revision:
            route.fulfill(status=409, json={'code': '40001'})
            return
        backend[owner] = {'revision': revision+1, 'payload': body['new_payload']}
        writes.append((owner, revision+1))
        route.fulfill(json={'revision': revision+1})
    elif path == '/auth/v1/logout':
        route.fulfill(json={})
    else:
        raise AssertionError(path)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'), headless=True, args=['--no-sandbox'])

    def page(owner=None):
        context = browser.new_context(viewport={'width': 390, 'height': 744})
        context.route(BASE+'**', app)
        context.route('https://test.supabase.co/**', cloud)
        context.route('https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/**', app)
        p = context.new_page()
        if os.environ.get('ENVIRONMENT_B_HIGH_RES_PACK'):
            p.set_default_timeout(120000)
        p.on('pageerror', lambda e: errors.append(str(e)))
        if owner:
            auth = {'access_token': owner, 'refresh_token': owner,
                    'user': {'id': owner, 'email': owner+'@example.com'}}
            p.add_init_script("localStorage.setItem('daily-words-v1:cloud-config',JSON.stringify({url:'https://test.supabase.co',key:'sb_publishable_test_public_key_12345'}));localStorage.setItem('daily-words-v1:cloud-auth',"+json.dumps(json.dumps(auth))+");")
        p.goto(BASE+'?pack=environment-b')
        p.wait_for_function("!location.search.includes('pack=')")
        if owner:
            p.wait_for_function('cloudReady&&!cloudBusy&&!!cloudBase')
        return p

    guest = page()
    assert guest.locator('#environmentBChoose').is_disabled()
    assert guest.evaluate("async()=>{try{await importPrivateEnvironmentBFile({size:1,text:()=>{throw Error('file must not be read')}});return false}catch(e){return e.message.includes('ログイン')}}")
    assert guest.evaluate('state.cards.length') == 5

    p = page('user-a')
    p.evaluate('window.testPack='+json.dumps(pack, ensure_ascii=False))
    # Existing public diagram is replaced; a personal photo and all reviews survive.
    before = p.evaluate("""async()=>{
      const folder={id:'old-general',name:'自分のノート',kind:'general',deleted:false};state.folders.push(folder);
      for(let i=0;i<2;i++){const row=testPack.cards[i],c=card([...row.fields],folder.id);c.id=row.id;c.fields[3]='自分のメモ';c.tags=['大切'];state.cards.push(c);enqueue(c.id)}
      const a=state.cards.find(c=>c.id==='envb26-000');a.fields[6]='https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/images/envb26-010.webp';updateMemory(a,true,false);
      const canvas=document.createElement('canvas');canvas.width=16;canvas.height=16;
      state.cards.find(c=>c.id==='envb26-001').fields[6]=await putCardImage(await new Promise(r=>canvas.toBlob(r)),imageOwner());
      persist();await syncCloud();return JSON.parse(JSON.stringify(state))
    }""")
    # A mobile file picker may trigger foreground auto-sync before its change event.
    # Keep that sync pending while selecting the file, then continue without reselecting.
    sync_control['hold_next_read'] = True
    p.evaluate('void syncCloud()')
    p.wait_for_function('cloudBusy')
    assert sync_control['held'] is not None
    p.locator('#environmentBFile').set_input_files({'name': 'private.json', 'mimeType': 'application/json', 'buffer': json.dumps(pack, ensure_ascii=False).encode()})
    assert '同期の完了を待っています' in p.locator('#environmentBStatus').inner_text(), p.locator('#environmentBStatus').inner_text()
    assert p.evaluate('privateEnvironmentBBusy')
    assert p.locator('#environmentBChoose').is_disabled()
    assert len(p.evaluate('state.cards')) == len(before['cards'])
    sync_control['held'].fulfill(json=[backend['user-a']])
    sync_control['held'] = None
    p.wait_for_function('!privateEnvironmentBBusy')
    assert '画像まで同期しました' in p.locator('#environmentBStatus').inner_text(), (p.locator('#environmentBStatus').inner_text(), p.locator('#cloudStatus').inner_text())
    result = p.evaluate('state')
    assert len(result['cards']) == 100
    originals = {c['id']: c for c in before['cards']}
    for c in result['cards']:
        if c['id'] in originals:
            old = originals[c['id']]
            assert c['fields'][:6] == old['fields'][:6]
            for key in ['memory', 'due', 'stage']:
                assert c[key] == old[key], (c['id'], key)
    a = next(c for c in result['cards'] if c['id'] == 'envb26-000')
    b = next(c for c in result['cards'] if c['id'] == 'envb26-001')
    assert a['fields'][6] == 'card-image:'+pack['cards'][0]['imageKey']
    assert a['imageSource']['text'] == pack['cards'][0]['caption']
    assert b['fields'][6] == originals[b['id']]['fields'][6] and 'imageSource' not in b
    assert result['learningHistory'] == before['learningHistory']
    assert sum(f['name'] == '環境B' and not f['deleted'] for f in result['folders']) == 1
    assert all(c['due'] == p.evaluate('today()') for c in result['cards'] if c['id'].startswith('envb26-') and c['id'] not in originals)
    cloud_rows = [c for c in backend['user-a']['payload']['cards'] if c['id'].startswith('envb26-')]
    assert len(cloud_rows) == 95 and all(c['fields'][6].startswith('data:image/') for c in cloud_rows)
    assert p.evaluate('''async()=>{for(const c of state.cards.filter(c=>c.id.startsWith('envb26-'))){const bitmap=await createImageBitmap(await cardImageBlob(c.fields[6],imageOwner()));if(!bitmap.width||!bitmap.height)return false;bitmap.close()}return true}''')
    assert not material_requests
    # Removing an image after import is respected, including on a repeat import.
    p.evaluate("state.cards.find(c=>c.id==='envb26-002').fields[6]='';persist()")
    snapshot = p.evaluate('syncString(state)')
    p.evaluate("async()=>{await importPrivateEnvironmentBFile(new File([JSON.stringify(testPack)],'private.json'))}")
    assert p.evaluate('syncString(state)') == snapshot
    count = len(writes)
    p.evaluate('syncCloud()')
    assert len(writes) == count
    # Another device with A sees the same private images and attribution.
    p2 = page('user-a')
    assert len(p2.evaluate('state.cards')) == 100
    assert p2.evaluate("state.cards.find(c=>c.id==='envb26-000').imageSource") == a['imageSource']
    p2.evaluate("const c=state.cards.find(c=>c.id==='envb26-003');state.session.queue=[{id:c.id,retry:false}];activeFolder=state.folders.find(f=>f.name==='環境B').id;activeTag='';revealed=true;tab('study');render()")
    p2.wait_for_function("document.querySelector('#studyContent .illustration')?.naturalWidth>0")
    assert p2.locator('.private-image-source').inner_text() == pack['cards'][3]['caption']
    p2.locator('#studyContent .illustration').click()
    assert p2.locator('#imageViewer').is_visible()
    p2.locator('#closeImageViewer').click()
    assert not p2.locator('#imageViewer').is_visible()
    p2.screenshot(path='/tmp/environment-b-private-mobile.png')
    # B in a different browser and B after logout in A's browser see no A cards/images.
    other = page('user-b')
    assert not any(c['id'].startswith('envb26-') for c in other.evaluate('state.cards'))
    ref = a['fields'][6]
    assert other.evaluate('async ref=>!(await imageRecord(imageOwner(),ref))', ref)
    p2.on('dialog', lambda d: d.accept())
    p2.locator('[data-tab=data]').click()
    p2.locator('#cloudLogout').click()
    p2.wait_for_function('cloudAuth===null')
    p2.evaluate("loginCloud({access_token:'user-b',refresh_token:'user-b',user:{id:'user-b',email:'user-b@example.com'}})")
    p2.wait_for_function('cloudReady&&!cloudBusy')
    assert not any(c['id'].startswith('envb26-') for c in p2.evaluate('state.cards'))
    assert p2.evaluate('async ref=>!(await imageRecord(imageOwner(),ref))', ref)
    # Corrupt image hashes reject the whole card change.
    bad = copy.deepcopy(pack)
    first = next(iter(bad['images']))
    bad['images']['0'*64] = bad['images'].pop(first)
    for row in bad['cards']:
        if row['imageKey'] == first:
            row['imageKey'] = '0'*64
    snap = other.evaluate('syncString(state)')
    assert other.evaluate("async x=>{try{await importPrivateEnvironmentBFile(new File([JSON.stringify(x)],'bad.json'));return false}catch(e){return e.message.includes('破損')}}", bad)
    assert other.evaluate('syncString(state)') == snap
    # A failed pending sync still permits account-local import, with honest sync status.
    offline_page = page('offline-user')
    sync_control['hold_next_read'] = True
    offline_page.evaluate('void syncCloud()')
    offline_page.wait_for_function('cloudBusy')
    offline_page.locator('#environmentBFile').set_input_files({'name': 'private.json', 'mimeType': 'application/json', 'buffer': json.dumps(pack, ensure_ascii=False).encode()})
    assert '同期の完了を待っています' in offline_page.locator('#environmentBStatus').inner_text()
    sync_control['offline'].add('offline-user')
    sync_control['held'].abort('failed')
    sync_control['held'] = None
    offline_page.wait_for_function('!privateEnvironmentBBusy')
    assert '端末への保存は完了' in offline_page.locator('#environmentBStatus').inner_text()
    assert 'クラウドは未同期' in offline_page.locator('#environmentBStatus').inner_text()
    assert len(offline_page.evaluate('state.cards')) == 100
    assert len(backend['offline-user']['payload']['cards']) == 5
    sync_control['offline'].remove('offline-user')
    offline_page.evaluate('syncCloud(true)')
    assert len(backend['offline-user']['payload']['cards']) == 100
    # Changing accounts during the wait must stop before even reading the selected file.
    waiting_page = page('waiting-user')
    waiting_before = waiting_page.evaluate('syncString(state)')
    sync_control['hold_next_read'] = True
    waiting_page.evaluate('void syncCloud()')
    waiting_page.wait_for_function('cloudBusy')
    waiting_page.evaluate("window.waitError=null;void importPrivateEnvironmentBFile({size:1,text:()=>{throw Error('file must not be read')}}).catch(e=>window.waitError=e.message)")
    assert '同期の完了を待っています' in waiting_page.locator('#environmentBStatus').inner_text()
    waiting_page.evaluate("cloudEpoch++;cloudAuth.user.id='another-user';activeStorageKey=cloudLocalKey('another-user')")
    sync_control['held'].fulfill(json=[backend['waiting-user']])
    sync_control['held'] = None
    waiting_page.wait_for_function('!privateEnvironmentBBusy')
    assert 'アカウントが変わった' in waiting_page.evaluate('waitError')
    assert waiting_page.evaluate('syncString(state)') == waiting_before
    assert not waiting_page.evaluate("localStorage.getItem(cloudLocalKey('another-user'))")
    # Switching accounts while the selected file is being read cannot apply its contents.
    other.evaluate("window.importResult=null;void importPrivateEnvironmentBFile({size:1,text:()=>new Promise(r=>window.releasePrivate=r)}).catch(e=>window.importResult=e.message)")
    other.evaluate("cloudEpoch++;cloudAuth.user.id='user-c';activeStorageKey=cloudLocalKey('user-c')")
    other.evaluate('x=>releasePrivate(JSON.stringify(x))', pack)
    other.wait_for_function('!privateEnvironmentBBusy')
    assert 'アカウントが変わった' in other.evaluate('importResult')
    assert other.evaluate('syncString(state)') == snap
    # Source notes survive image-inclusive JSON backup and a genuine three-way merge.
    assert p.evaluate("async()=>{const out=await exportCardImages(state,imageOwner());return syncString(validate(await importCardImages(out,imageOwner())))===syncString(state)}")
    assert p.evaluate("()=>{const base=structuredClone(state),l=structuredClone(base),r=structuredClone(base);l.cards.find(c=>c.id==='envb26-000').fields[3]='new note';r.cards.find(c=>c.id==='envb26-000').tags.push('remote');return mergeStudyData(l,r,base).cards.find(c=>c.id==='envb26-000').imageSource.text}") == pack['cards'][0]['caption']
    # A higher-resolution revision replaces only the exact previous textbook image.
    high = copy.deepcopy(pack)
    high['imageRevision'] = 2
    high['images'] = {}
    replacements = {}
    for key, color in zip(pack['images'], ['green', 'purple']*48):
        data = BytesIO()
        Image.new('RGB', (96, 128), color).save(data, format='WEBP', lossless=True)
        blob = data.getvalue()
        image_key = hashlib.sha256(blob).hexdigest()
        replacements[key] = image_key
        high['images'][image_key] = {'mime': 'image/webp', 'base64': base64.b64encode(blob).decode()}
    for row in high['cards']:
        row['previousImageKey'] = row['imageKey']
        row['imageKey'] = replacements[row['imageKey']]
        row['caption'] += '（高画質）'
    if os.environ.get('ENVIRONMENT_B_HIGH_RES_PACK'):
        high = json.loads(Path(os.environ['ENVIRONMENT_B_HIGH_RES_PACK']).read_text())
    p.evaluate("const c=state.cards.find(c=>c.id==='envb26-003');c.fields[3]='追加後の自分のメモ';c.tags=['自分の単元'];persist()")
    old_state = p.evaluate('state')
    old_cards = {c['id']: c for c in old_state['cards']}
    p.evaluate("()=>{window.highFixture=null;window.validateHighFixture=validatePrivateEnvironmentBPack;validatePrivateEnvironmentBPack=function(pack){const out=validateHighFixture(pack);if(pack.imageRevision===2)highFixture=pack;return out}}")
    p.locator('#environmentBFile').set_input_files({'name': 'high.json', 'mimeType': 'application/json', 'buffer': json.dumps(high, ensure_ascii=False).encode()})
    p.wait_for_function('!privateEnvironmentBBusy')
    assert '画像まで同期しました' in p.locator('#environmentBStatus').inner_text(), (p.locator('#environmentBStatus').inner_text(), p.locator('#cloudStatus').inner_text())
    high_state = p.evaluate('state')
    assert len(high_state['cards']) == len(old_state['cards'])
    assert high_state['learningHistory'] == old_state['learningHistory']
    for c in high_state['cards']:
        old = old_cards[c['id']]
        assert c['fields'][:6] == old['fields'][:6]
        for key in ['tags', 'folderId', 'sharedFolderIds', 'mergedIds', 'memory', 'due', 'stage']:
            assert c[key] == old[key], (c['id'], key)
        if not c['id'].startswith('envb26-'):
            assert c == old
    for row in high['cards']:
        c = next(c for c in high_state['cards'] if c['id'] == row['id'])
        old = old_cards[row['id']]
        expected = 'card-image:'+row['imageKey'] if old['fields'][6] == 'card-image:'+row['previousImageKey'] else old['fields'][6]
        assert c['fields'][6] == expected
    assert next(c for c in high_state['cards'] if c['id'] == 'envb26-002')['fields'][6] == ''
    assert next(c for c in high_state['cards'] if c['id'] == 'envb26-001')['fields'][6] == originals['envb26-001']['fields'][6]
    # An account with the earlier public pack also retains its edited unit tags.
    legacy = copy.deepcopy(old_state)
    for c in legacy['cards']:
        c['tagPresets'] = [t for t in c['tagPresets'] if not t.startswith('environment-b-private-')]
        if c['id'] == 'envb26-000':
            c['tags'] = ['編集した単元']
            c['fields'][6] = 'https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/images/envb26-010.webp'
    legacy_result = p.evaluate("x=>combinePrivateEnvironmentBPack(x,highFixture,new Map(Object.keys(highFixture.images).map(k=>[k,'card-image:'+k]))).state", legacy)
    legacy_card = next(c for c in legacy_result['cards'] if c['id'] == 'envb26-000')
    assert legacy_card['tags'] == ['編集した単元']
    assert legacy_card['fields'][6] == 'card-image:'+high['cards'][0]['imageKey']
    p.evaluate("state.cards.find(c=>c.id==='envb26-003').fields[6]='';persist()")
    high_snapshot = p.evaluate('syncString(state)')
    p.evaluate("async()=>{await importPrivateEnvironmentBFile(new File([JSON.stringify(highFixture)],'repeat-high.json'))}")
    assert p.evaluate('syncString(state)') == high_snapshot
    p.evaluate("async()=>{await importPrivateEnvironmentBFile(new File([JSON.stringify(testPack)],'old.json'))}")
    assert p.evaluate('syncString(state)') == high_snapshot
    # A clean account can import the new file directly, with no old pack needed.
    fresh = page('high-new-user')
    fresh.locator('#environmentBFile').set_input_files({'name': 'high.json', 'mimeType': 'application/json', 'buffer': json.dumps(high, ensure_ascii=False).encode()})
    fresh.wait_for_function('!privateEnvironmentBBusy')
    assert '画像まで同期しました' in fresh.locator('#environmentBStatus').inner_text()
    assert len(fresh.evaluate('state.cards')) == 100
    assert fresh.evaluate('''async()=>{for(const c of state.cards.filter(c=>c.id.startsWith('envb26-'))){const bitmap=await createImageBitmap(await cardImageBlob(c.fields[6],imageOwner()));if(!bitmap.width||!bitmap.height)return false;bitmap.close()}return true}''')
    high_phone = page('user-a')
    assert high_phone.evaluate("state.cards.find(c=>c.id==='envb26-000').fields[6]") == 'card-image:'+high['cards'][0]['imageKey']
    assert high_phone.evaluate("state.cards.find(c=>c.id==='envb26-000').imageSource.text") == high['cards'][0]['caption']
    high_phone.evaluate("const c=state.cards.find(c=>c.id==='envb26-034');activeFolder=c.folderId;activeTag='';state.session.queue=[{id:c.id,retry:false}];revealed=true;tab('study');render()")
    high_phone.wait_for_function("document.querySelector('#studyContent .illustration')?.naturalWidth>0")
    capture = Path(os.environ.get('ENVIRONMENT_B_REVIEW_DIR', '/tmp'))
    capture.mkdir(parents=True, exist_ok=True)
    high_phone.screenshot(path=str(capture/'app-mobile.png'))
    high_phone.locator('#studyContent .illustration').click()
    high_phone.screenshot(path=str(capture/'app-fullscreen.png'))
    assert p.evaluate("()=>{try{validatePrivateEnvironmentBPack({...highFixture,imageRevision:3});return false}catch(e){return true}}")
    assert p.evaluate("()=>{const invalid={...highFixture,cards:highFixture.cards.map(c=>({...c}))};delete invalid.cards[0].previousImageKey;try{validatePrivateEnvironmentBPack(invalid);return false}catch(e){return true}}")
    assert not errors, errors
    browser.close()
print('PASS: selected file waits for auto-sync; failed sync permits local import and reconnect sync; account changes stop safely; anonymous gate and owner isolation; 95-card private import; high-resolution upgrade replaces only old textbook images; custom photos/removals/text/tags/reviews/history preserved; direct v2 import and same-account image sync; repeat and older-pack imports preserve edits; malformed revisions rejected; no public material requests.')
