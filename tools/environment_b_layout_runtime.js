// Move the previously split Environment B set without creating or reviewing any cards.
const ENV_B_LAYOUT_PRESET='environment-b-layout-v2';
const ENV_B_UNIT_NAMES=['給水設備','給湯設備','排水設備','排水処理設備','衛生器具設備','消火設備'];
function environmentBLayoutCards(input){
 const folders=input.folders||[],general=new Set(folders.filter(f=>!f.deleted&&f.kind==='general').map(f=>f.id)),legacy=new Set(folders.filter(f=>!f.deleted&&f.kind==='general'&&ENV_B_UNIT_NAMES.some(n=>f.name==='環境B・'+n)).map(f=>f.id));
 return {legacy,cards:(input.cards||[]).filter(c=>general.has(c.folderId)&&([c.folderId,...(c.sharedFolderIds||[])].some(id=>legacy.has(id))||(!(c.tagPresets||[]).includes(ENV_B_LAYOUT_PRESET)&&((c.tags||[]).includes('環境B')||(c.tagPresets||[]).includes('environment-b-v1')||[c.id,...(c.mergedIds||[])].some(id=>/^envb26-\d{3}$/.test(id))))))};
}
function environmentBLayoutPending(input){return environmentBLayoutCards(input||{}).cards.length>0}
function environmentBSourceUnit(c){
 const id=[c.id,...c.mergedIds].find(id=>/^envb26-\d{3}$/.test(id));if(!id)return '';
 const n=Number(id.slice(-3));return n<26?ENV_B_UNIT_NAMES[0]:n<32?ENV_B_UNIT_NAMES[1]:n<55?ENV_B_UNIT_NAMES[2]:n<70?ENV_B_UNIT_NAMES[3]:n<78?ENV_B_UNIT_NAMES[4]:n<95?ENV_B_UNIT_NAMES[5]:'';
}
function applyEnvironmentBLayout(input,ensure=false){
 const {legacy,cards}=environmentBLayoutCards(input);if(!cards.length&&!ensure)return null;
 let target=input.folders.find(f=>!f.deleted&&f.kind==='general'&&f.name==='環境B');
 if(!target){let id='environment-b',n=1;while(input.folders.some(f=>f.id===id))id='environment-b-'+n++;target={id,name:'環境B',kind:'general',deleted:false};input.folders.push(target)}
 for(const c of cards){
  const unitTags=[...new Set([environmentBSourceUnit(c),...[c.folderId,...c.sharedFolderIds].map(id=>input.folders.find(f=>f.id===id)).filter(f=>f&&legacy.has(f.id)).map(f=>f.name.slice(4))])].filter(Boolean);
  const shared=c.sharedFolderIds.filter(id=>id!==target.id&&!legacy.has(id));if(c.folderId!==target.id&&!legacy.has(c.folderId))shared.push(c.folderId);
  c.folderId=target.id;c.sharedFolderIds=validateStringSet(shared,'共有フォルダ');c.tags=validateTags([...c.tags.filter(t=>t!=='環境B'),...unitTags]);c.tagPresets=validateStringSet([...c.tagPresets,ENV_B_LAYOUT_PRESET],'分類の適用履歴');
 }
 for(const f of input.folders)if(legacy.has(f.id)&&!input.cards.some(c=>c.folderId===f.id||c.sharedFolderIds.includes(f.id)))f.deleted=true;
 const oldDone=[...legacy].reduce((n,id)=>n+(input.session.doneByFolder?.[id]||0),0),reviewed=input.cards.filter(c=>c.folderId===target.id||c.sharedFolderIds.includes(target.id)).reduce((n,c)=>n+(input.session.reviewCounts?.[c.id]||0),0);
 input.session.doneByFolder??={};input.session.doneByFolder[target.id]=Math.max(input.session.doneByFolder[target.id]||0,oldDone,reviewed);return target;
}
