// Opt-in installation: only an explicit ?pack=part7-score-book link imports this set.
let requestedScorePackBusy=false;
const SCORE_PACK_ID='part7-score-book-v1',SCORE_PACK_TAG='Part7を全部読んでスコアを稼ぐ本';
function scorePackPanelMessage(message,error=false){
 $('scorePackPanel').hidden=false;$('scorePackStatus').textContent=message;$('scorePackStatus').setAttribute('role',error?'alert':'status');
}
function validateScorePack(pack){
 if(pack?.version!==1||pack.id!==SCORE_PACK_ID||pack.tag!==SCORE_PACK_TAG||pack.count!==47||!Array.isArray(pack.cards)||pack.cards.length!==47)throw Error('追加セットの形式が正しくありません。');
 const ids=new Set(),words=new Set();
 for(const [i,row] of pack.cards.entries()){
  if(row.id!=='part7-score-book-'+String(i+1).padStart(3,'0')||ids.has(row.id)||!Array.isArray(row.fields)||row.fields.length!==7||row.fields.some(v=>typeof v!=='string')||!row.fields[0].trim()||!row.fields[1].trim()||words.has(row.fields[0]))throw Error('カードの形式が正しくありません。');
  if(!/^https:\/\/kmhrt16436-beep\.github\.io\/vocab-app\/study\/english\/part7-score-book\/images\/sheet-\d{2}\.svg#card-[1-4]$/.test(row.fields[6]))throw Error('画像の形式が正しくありません。');
  ids.add(row.id);words.add(row.fields[0]);
 }
 return pack;
}
function combineScorePack(input,pack,targetFolder){
 validateScorePack(pack);const next=validate(JSON.parse(JSON.stringify(input))),folder=next.folders.find(f=>f.id===targetFolder&&!f.deleted&&f.kind==='vocabulary');
 if(!folder)throw Error('追加先の英単語フォルダがありません。');let added=0,updated=0,kept=0;
 for(const row of pack.cards){
  let existing=next.cards.find(c=>c.id===row.id||c.mergedIds.includes(row.id));
  if(!existing)existing=next.cards.filter(c=>next.folders.find(f=>f.id===c.folderId)?.kind==='vocabulary'&&c.fields[0].normalize('NFKC').trim().toLowerCase()===row.fields[0].normalize('NFKC').trim().toLowerCase()).sort((a,b)=>Number(b.folderId===folder.id)-Number(a.folderId===folder.id)||b.memory.reviews-a.memory.reviews||a.id.localeCompare(b.id))[0];
  if(existing){
   if(existing.id!==row.id)existing.mergedIds=validateStringSet([...existing.mergedIds,row.id],'統合元ID');
   existing.tags=validateTags([...existing.tags,SCORE_PACK_TAG]);if(existing.folderId!==folder.id)existing.sharedFolderIds=validateStringSet([...existing.sharedFolderIds,folder.id],'共有フォルダ');
   if(existing.tagPresets.includes(SCORE_PACK_ID)){kept++;continue}
   // A reused card retains its content, custom artwork and complete learning history.
   existing.tagPresets=validateStringSet([...existing.tagPresets,SCORE_PACK_ID],'セットの適用履歴');updated++;
  }else{
   const c=card([...row.fields],folder.id);c.id=row.id;c.tags=[SCORE_PACK_TAG];c.tagPresets=[SCORE_PACK_ID];next.cards.push(c);next.session.queue.push({id:c.id,retry:false});added++;
  }
 }
 return {state:validate(next),added,updated,kept};
}
async function installRequestedScorePack(){
 if(new URLSearchParams(location.search).get('pack')!=='part7-score-book'||requestedScorePackBusy)return;
 tab('data');
 if(storageBlocked){scorePackPanelMessage('保存データを読み込めていないため追加を停止しました。元のデータを復元してから再度開いてください。',true);return}
 if(localStorage.getItem(AUTH_KEY)&&(!cloudAuth?.user?.id||!cloudReady||!cloudBase)){
  scorePackPanelMessage('ログインと同期が完了すると「Part7を全部読んでスコアを稼ぐ本」を追加します。接続状態を確認してください。');return;
 }
 if(cloudBusy){setTimeout(installRequestedScorePack,1200);return}
 requestedScorePackBusy=true;const owner=activeStorageKey,epoch=cloudEpoch;scorePackPanelMessage('「Part7を全部読んでスコアを稼ぐ本」47枚の画像付きカードを読み込んでいます。');tab('data');
 try{
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),20000);let pack;
  try{const response=await fetch('./study/english/part7-score-book/cards.json',{cache:'no-cache',signal:controller.signal});if(!response.ok)throw Error('追加セットを取得できませんでした。');pack=validateScorePack(await response.json())}finally{clearTimeout(timeout)}
  if(owner!==activeStorageKey||epoch!==cloudEpoch)throw Error('アカウントが変わったため追加を停止しました。追加用リンクを開き直してください。');
  syncDay();const target=state.folders.find(f=>f.id===DEFAULT_FOLDER&&!f.deleted&&f.kind==='vocabulary')||state.folders.find(f=>!f.deleted&&f.kind==='vocabulary');if(!target)throw Error('英単語フォルダを作成してから追加してください。');
  const before=JSON.stringify(state),backup=owner+':before-pack:'+SCORE_PACK_ID;if(!localStorage.getItem(backup))localStorage.setItem(backup,before);
  const result=combineScorePack(state,pack,target.id);localStorage.setItem(owner,JSON.stringify(result.state));state=result.state;activeFolder=target.id;activeTag=SCORE_PACK_TAG;localStorage.setItem(FOLDER_VIEW_KEY,activeFolder);localStorage.setItem(TAG_VIEW_KEY,activeTag);revealed=false;orderStudyQueue();persist();render();
  const url=new URL(location.href);url.searchParams.delete('pack');history.replaceState(null,'',url.pathname+url.search+url.hash);
  scorePackPanelMessage(`「Part7を全部読んでスコアを稼ぐ本」に追加しました。新規${result.added}枚・既存カードにタグを追加${result.updated}枚・登録済み${result.kept}枚。元のタグと復習履歴は引き継いでいます。`);
  $('scorePackStudy').hidden=false;if(cloudReady)await syncCloud();
 }catch(e){scorePackPanelMessage('追加できませんでした：'+e.message+' 接続後、このリンクを開き直すと再試行できます。',true)}
 finally{requestedScorePackBusy=false}
}
$('scorePackStudy').onclick=()=>tab('study');
$('scorePackBackup').onclick=async()=>{const value=localStorage.getItem(activeStorageKey+':before-pack:'+SCORE_PACK_ID);if(!value){scorePackPanelMessage('この端末には追加前のバックアップがありません。',true);return}try{const payload=await exportCardImages(JSON.parse(value),activeStorageKey),blob=new Blob([JSON.stringify(payload)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='before-part7-score-book.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){scorePackPanelMessage('バックアップを保存できません：'+e.message,true)}};
window.addEventListener('online',installRequestedScorePack);
