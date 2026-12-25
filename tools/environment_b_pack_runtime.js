// Explicit installation; ordinary visits never change an account's cards.
const ENV_B_PACK_ID='environment-b-v1',ENV_B_PACK_TAG='環境B';
let environmentBPackBusy=false;
function environmentBMessage(text,error=false){$('environmentBStatus').textContent=text;$('environmentBStatus').setAttribute('role',error?'alert':'status')}
function validateEnvironmentBPack(pack){
 if(pack?.version!==1||pack.id!==ENV_B_PACK_ID||pack.tag!==ENV_B_PACK_TAG||pack.count!==95||!Array.isArray(pack.cards)||pack.cards.length!==95||!Array.isArray(pack.folders)||pack.folders.length!==6)throw Error('環境Bのセット形式が正しくありません。');
 const folders=new Set();for(const [i,f] of pack.folders.entries()){if(f?.id!=='envb'+(i+1)||f.kind!=='general'||f.deleted!==false||typeof f.name!=='string'||!f.name.startsWith('環境B・'))throw Error('環境Bの分野が不正です。');folders.add(f.id)}
 for(const [i,c] of pack.cards.entries()){
  if(c.id!=='envb26-'+String(i).padStart(3,'0')||!folders.has(c.folderId)||!Array.isArray(c.fields)||c.fields.length!==7||c.fields.some(f=>typeof f!=='string')||!c.fields[0].trim()||!c.fields[1].trim()||!Array.isArray(c.tags)||!c.tags.includes(ENV_B_PACK_TAG))throw Error('環境Bのカードが不正です。');
  validateTags(c.tags);if(c.fields[6]&&c.fields[6]!=='https://kmhrt16436-beep.github.io/vocab-app/study/environment-b/images/'+c.id+'.webp')throw Error('環境Bの図の参照が不正です。');
 }
 return pack;
}
function combineEnvironmentBPack(input,pack){
 validateEnvironmentBPack(pack);const next=validate(JSON.parse(JSON.stringify(input))),folders=new Map();let added=0,reused=0,kept=0;
 for(const source of pack.folders){
  let target=next.folders.find(f=>!f.deleted&&f.kind==='general'&&f.id===source.id&&f.name===source.name)||next.folders.find(f=>!f.deleted&&f.kind==='general'&&f.name===source.name);
  if(!target){target={...source,id:next.folders.some(f=>f.id===source.id)?uid():source.id};next.folders.push(target)}folders.set(source.id,target.id);
 }
 const norm=s=>s.normalize('NFKC').trim();
 for(const row of pack.cards){
  const target=folders.get(row.folderId);let existing=next.cards.find(c=>c.id===row.id||c.mergedIds.includes(row.id));
  if(existing&&next.folders.find(f=>f.id===existing.folderId)?.kind!=='general')throw Error('同じIDが別の教科で使われているため、追加を停止しました。');
  if(!existing)existing=next.cards.filter(c=>next.folders.find(f=>f.id===c.folderId)?.kind==='general'&&norm(c.fields[0])===norm(row.fields[0])&&norm(c.fields[1])===norm(row.fields[1])).sort((a,b)=>Number(b.folderId===target)-Number(a.folderId===target)||b.memory.reviews-a.memory.reviews||a.id.localeCompare(b.id))[0];
  if(existing){
   if(existing.id!==row.id)existing.mergedIds=validateStringSet([...existing.mergedIds,row.id],'統合元ID');
   existing.tags=validateTags([...existing.tags,...row.tags,ENV_B_PACK_TAG]);if(existing.folderId!==target)existing.sharedFolderIds=validateStringSet([...existing.sharedFolderIds,target],'共有フォルダ');
   if(existing.tagPresets.includes(ENV_B_PACK_ID)){kept++;continue}
   if(!existing.fields[6]&&row.fields[6])existing.fields[6]=row.fields[6];existing.tagPresets=validateStringSet([...existing.tagPresets,ENV_B_PACK_ID],'セットの適用履歴');reused++;
  }else{
   const c=card([...row.fields],target);c.id=row.id;c.tags=validateTags([...row.tags,ENV_B_PACK_TAG]);c.tagPresets=[ENV_B_PACK_ID];next.cards.push(c);next.session.queue.push({id:c.id,retry:false});added++;
  }
 }
 return {state:validate(next),added,reused,kept};
}
async function installRequestedEnvironmentBPack(){
 if(new URLSearchParams(location.search).get('pack')!=='environment-b'||environmentBPackBusy)return;
 tab('data');$('environmentBPanel').scrollIntoView({block:'start'});
 if(storageBlocked){environmentBMessage('保存データを読み込めていないため追加を停止しました。',true);return}
 if(localStorage.getItem(AUTH_KEY)&&(!cloudAuth?.user?.id||!cloudReady||!cloudBase)){environmentBMessage('ログインと同期が完了すると「環境B」を追加します。接続状態を確認してください。');return}
 if(cloudBusy){setTimeout(installRequestedEnvironmentBPack,1200);return}
 environmentBPackBusy=true;const owner=activeStorageKey,epoch=cloudEpoch;environmentBMessage('「環境B」95枚と図6枚を読み込んでいます。');
 try{
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),20000);let pack;
  try{const response=await fetch('./study/environment-b/cards.json',{cache:'no-cache',signal:controller.signal});if(!response.ok)throw Error('セットを取得できませんでした。');pack=validateEnvironmentBPack(await response.json())}finally{clearTimeout(timeout)}
  if(owner!==activeStorageKey||epoch!==cloudEpoch)throw Error('アカウントが変わったため追加を停止しました。');
  syncDay();const before=JSON.stringify(state),backup=owner+':before-pack:'+ENV_B_PACK_ID;if(!localStorage.getItem(backup))localStorage.setItem(backup,before);
  const result=combineEnvironmentBPack(state,pack);localStorage.setItem(owner,JSON.stringify(result.state));state=result.state;activeFolder=ALL_FOLDERS;activeTag=ENV_B_PACK_TAG;localStorage.setItem(FOLDER_VIEW_KEY,activeFolder);localStorage.setItem(TAG_VIEW_KEY,activeTag);revealed=false;orderStudyQueue();persist();render();
  const url=new URL(location.href);url.searchParams.delete('pack');history.replaceState(null,'',url.pathname+url.search+url.hash);
  environmentBMessage(`「環境B」タグに追加しました。新規${result.added}枚・既存カードを再利用${result.reused}枚・登録済み${result.kept}枚。`);$('environmentBStudy').hidden=false;if(cloudReady)await syncCloud();
 }catch(e){environmentBMessage('追加できませんでした：'+e.message+' 接続後にもう一度追加してください。',true)}
 finally{environmentBPackBusy=false}
}
$('environmentBAdd').onclick=()=>{const url=new URL(location.href);url.searchParams.set('pack','environment-b');history.replaceState(null,'',url.pathname+url.search+url.hash);installRequestedEnvironmentBPack()};
$('environmentBStudy').onclick=()=>{activeFolder=ALL_FOLDERS;activeTag=ENV_B_PACK_TAG;localStorage.setItem(FOLDER_VIEW_KEY,activeFolder);localStorage.setItem(TAG_VIEW_KEY,activeTag);tab('study')};
$('environmentBBackup').onclick=async()=>{const raw=localStorage.getItem(activeStorageKey+':before-pack:'+ENV_B_PACK_ID);if(!raw){environmentBMessage('この端末には追加前のバックアップがありません。',true);return}try{const payload=await exportCardImages(JSON.parse(raw),activeStorageKey),blob=new Blob([JSON.stringify(payload)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='before-environment-b.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){environmentBMessage('バックアップを保存できません：'+e.message,true)}};
window.addEventListener('online',installRequestedEnvironmentBPack);
