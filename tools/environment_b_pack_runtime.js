// Environment B material is imported from a local file into the signed-in account only.
const ENV_B_PACK_ID='environment-b-v1',ENV_B_PRIVATE_ID='environment-b-private-textbook-v1';
let privateEnvironmentBBusy=false;
function environmentBMessage(text,error=false){$('environmentBStatus').textContent=text;$('environmentBStatus').setAttribute('role',error?'alert':'status')}
function privateEnvironmentBOwner(){
 if(storageBlocked)throw Error('保存データを読み込めていないため追加を停止しました。');
 if(!cloudAuth?.user?.id||!cloudReady||!cloudBase||activeStorageKey!==cloudLocalKey(cloudAuth.user.id))throw Error('普段使っているアカウントでログインし、同期が終わってから追加してください。');
 return activeStorageKey;
}
function renderPrivateEnvironmentBAccount(){
 const logged=!!cloudAuth?.user?.id&&cloudReady&&!!cloudBase&&activeStorageKey===cloudLocalKey(cloudAuth.user.id);
 $('environmentBIdentity').textContent=logged?'保存先：'+(cloudAuth.user.email||'ログイン中のアカウント'):'同じアカウントでログインすると、非公開ファイルから追加できます。';
 $('environmentBChoose').disabled=!logged||privateEnvironmentBBusy;
}
function validatePrivateEnvironmentBPack(pack){
 if(pack?.version!==1||pack.type!=='environment-b-private-pack'||pack.id!==ENV_B_PRIVATE_ID||pack.title!=='環境B'||!Array.isArray(pack.cards)||pack.cards.length!==95||!pack.images||typeof pack.images!=='object'||Array.isArray(pack.images))throw Error('環境Bの非公開追加ファイルではありません。');
 const revision=pack.imageRevision??1;if(!Number.isInteger(revision)||revision<1||revision>2)throw Error('画像の更新版が不正です。');
 const keys=Object.keys(pack.images);if(!keys.length||keys.length>95)throw Error('画像データの数が不正です。');let total=0;
 for(const key of keys){const img=pack.images[key];if(!/^[a-f0-9]{64}$/.test(key)||img?.mime!=='image/webp'||typeof img.base64!=='string'||!img.base64||img.base64.length>8*1024*1024||!/^[A-Za-z0-9+/]+={0,2}$/.test(img.base64))throw Error('画像データの形式が不正です。');total+=img.base64.length}
 if(total>48*1024*1024)throw Error('画像データが大きすぎます。');
 for(const [i,c] of pack.cards.entries()){
  if(c?.id!=='envb26-'+String(i).padStart(3,'0')||!Array.isArray(c.fields)||c.fields.length!==7||c.fields.some(f=>typeof f!=='string')||!c.fields[0].trim()||!c.fields[1].trim()||c.fields[6]!==''||!keys.includes(c.imageKey)||typeof c.caption!=='string'||!c.caption||c.caption.length>400||(revision>1&&!/^[a-f0-9]{64}$/.test(c.previousImageKey||'')))throw Error('カードの形式が不正です。');validateTags(c.tags);
 }
 return pack;
}
function combinePrivateEnvironmentBPack(input,pack,refs){
 validatePrivateEnvironmentBPack(pack);const next=validate(JSON.parse(JSON.stringify(input))),folder=applyEnvironmentBLayout(next,true);let added=0,updated=0,kept=0;
 const revision=pack.imageRevision??1,preset=revision===1?ENV_B_PRIVATE_ID:ENV_B_PRIVATE_ID+':images-v'+revision;
 const norm=s=>s.normalize('NFKC').trim();
 for(const row of pack.cards){
  const ref=refs.get(row.imageKey);if(!CARD_IMAGE_REF.test(ref||''))throw Error('画像を保存できていません。');
  let c=next.cards.find(c=>c.id===row.id||c.mergedIds.includes(row.id));
  if(c&&next.folders.find(f=>f.id===c.folderId)?.kind!=='general')throw Error('同じIDがほかの教科で使われています。');
  if(!c)c=next.cards.filter(c=>next.folders.find(f=>f.id===c.folderId)?.kind==='general'&&norm(c.fields[0])===norm(row.fields[0])&&norm(c.fields[1])===norm(row.fields[1])).sort((a,b)=>b.memory.reviews-a.memory.reviews||a.id.localeCompare(b.id))[0];
  const applied=c?.tagPresets.includes(ENV_B_PRIVATE_ID+':images-v2')?2:c?.tagPresets.includes(ENV_B_PRIVATE_ID)?1:0;
  if(applied>=revision){kept++;continue}
  if(applied){
   if(c.fields[6]==='card-image:'+row.previousImageKey){c.fields[6]=ref;c.imageSource={image:ref,text:row.caption};updated++}else kept++;
   c.tagPresets=validateStringSet([...c.tagPresets,preset],'適用履歴');continue;
  }
  const created=!c;
  if(created){c=card([...row.fields],folder.id);c.id=row.id;next.cards.push(c);next.session.queue.push({id:c.id,retry:false});added++}else{if(c.id!==row.id)c.mergedIds=validateStringSet([...c.mergedIds,row.id],'統合元ID');if(c.folderId!==folder.id)c.sharedFolderIds=validateStringSet([...c.sharedFolderIds,folder.id],'共有フォルダ');updated++}
  if(created||revision===1)c.tags=validateTags([...c.tags,...row.tags.filter(t=>t!=='環境B')]);
  if(!c.fields[6].trim()||c.fields[6].startsWith('https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/')||(revision>1&&c.fields[6]==='card-image:'+row.previousImageKey)){c.fields[6]=ref;c.imageSource={image:ref,text:row.caption}}
  c.tagPresets=validateStringSet([...c.tagPresets,ENV_B_PACK_ID,ENV_B_LAYOUT_PRESET,ENV_B_PRIVATE_ID,preset],'適用履歴');
 }
 return {state:validate(next),added,updated,kept,folderId:folder.id};
}
async function waitPrivateEnvironmentBSync(sameOwner){
 while(cloudBusy){
  environmentBMessage('同期の完了を待っています。終わり次第、選択したファイルを自動で追加します。');
  await cloudSyncFinished;sameOwner();
 }
 sameOwner();
}
async function importPrivateEnvironmentBFile(file){
 if(privateEnvironmentBBusy)return;
 const owner=privateEnvironmentBOwner(),epoch=cloudEpoch;
 if(!file||file.size>64*1024*1024)throw Error('64MB以下の非公開追加用JSONファイルを選んでください。');
 privateEnvironmentBBusy=true;renderPrivateEnvironmentBAccount();environmentBMessage('非公開ファイルの画像を保存しています。');
 const sameOwner=()=>{if(owner!==activeStorageKey||epoch!==cloudEpoch||cloudLocalKey(cloudAuth?.user?.id)!==owner)throw Error('アカウントが変わったため追加を停止しました。')};
 try{
  await waitPrivateEnvironmentBSync(sameOwner);sameOwner();environmentBMessage('非公開ファイルの画像を保存しています。');
  const pack=validatePrivateEnvironmentBPack(JSON.parse(await file.text()));sameOwner();const refs=new Map();let saved=0;const imageTotal=Object.keys(pack.images).length;
  for(const [key,img] of Object.entries(pack.images)){
   const blob=inlineImageBlob('data:'+img.mime+';base64,'+img.base64),header=new Uint8Array(await blob.slice(0,12).arrayBuffer());sameOwner();
   if(String.fromCharCode(...header.slice(0,4))!=='RIFF'||String.fromCharCode(...header.slice(8,12))!=='WEBP')throw Error('画像データを読み込めません。');
   const ref=await putCardImage(blob,owner);sameOwner();if(ref!=='card-image:'+key)throw Error('画像データが破損しています。');refs.set(key,ref);saved++;if(saved%4===0||saved===imageTotal)environmentBMessage(`画像を保存しています（${saved}/${imageTotal}点）。このままお待ちください。`);
  }
  await waitPrivateEnvironmentBSync(sameOwner);sameOwner();syncDay();const backup=owner+':before-environment-b-private-images'+((pack.imageRevision??1)>1?':v'+pack.imageRevision:'');if(!localStorage.getItem(backup))localStorage.setItem(backup,JSON.stringify(state));
  const result=combinePrivateEnvironmentBPack(state,pack,refs);localStorage.setItem(owner,JSON.stringify(result.state));state=result.state;activeFolder=result.folderId;activeTag='';localStorage.setItem(FOLDER_VIEW_KEY,activeFolder);localStorage.setItem(TAG_VIEW_KEY,'');revealed=false;orderStudyQueue();persist();render();$('environmentBStudy').hidden=false;
  environmentBMessage(`「環境B」をアカウント内に保存しました。新規${result.added}枚・既存カード${result.updated}枚・登録済み${result.kept}枚。画像を同期しています。`);
  await syncCloud();sameOwner();environmentBMessage(cloudBase===syncString(state)?'「環境B」の画像まで同期しました。同じアカウントのスマホ・PCで使えます。':'端末への保存は完了しました。クラウドは未同期です。接続後に「今すぐ同期」を押してください。');
 }finally{privateEnvironmentBBusy=false;renderPrivateEnvironmentBAccount()}
}
async function installRequestedEnvironmentBPack(){
 if(new URLSearchParams(location.search).get('pack')!=='environment-b')return;
 tab('data');$('environmentBPanel').scrollIntoView({block:'start'});renderPrivateEnvironmentBAccount();environmentBMessage('環境Bは非公開ファイルから追加します。ログイン後に「非公開ファイルを選ぶ」を押してください。');
 const url=new URL(location.href);url.searchParams.delete('pack');history.replaceState(null,'',url.pathname+url.search+url.hash);
}
$('environmentBChoose').onclick=()=>{try{privateEnvironmentBOwner();$('environmentBFile').click()}catch(e){environmentBMessage(e.message,true)}};
$('environmentBFile').onchange=async()=>{const file=$('environmentBFile').files[0];try{if(file)await importPrivateEnvironmentBFile(file)}catch(e){environmentBMessage('追加できませんでした：'+e.message,true)}finally{$('environmentBFile').value=''}};
$('environmentBStudy').onclick=()=>{const f=state.folders.find(f=>!f.deleted&&f.kind==='general'&&f.name==='環境B');if(f){activeTag='';localStorage.setItem(TAG_VIEW_KEY,'');selectFolder(f.id);tab('study')}};
window.addEventListener('online',renderPrivateEnvironmentBAccount);
