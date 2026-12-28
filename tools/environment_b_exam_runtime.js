// Classify existing private cards by the user's confirmed exam memo.
// Only stable card IDs and tags are public; no textbook, card text, or private memo is deployed.
const ENV_B_EXAM_PRESET='environment-b-exam-memo-v1';
const ENV_B_EXAM_CORE=new Set([
 ...Array.from({length:20},(_,i)=>i),26,
 ...Array.from({length:16},(_,i)=>32+i),
 ...Array.from({length:4},(_,i)=>55+i),70,71,72,
 ...Array.from({length:10},(_,i)=>78+i)
]);
const ENV_B_EXAM_OUTSIDE=new Set([20,24,25,69]);
function environmentBExamCards(input){
 const general=new Set((input?.folders||[]).filter(f=>!f.deleted&&f.kind==='general').map(f=>f.id));
 return (input?.cards||[]).filter(c=>general.has(c.folderId)).map(c=>{
  const id=[c.id,...(c.mergedIds||[])].find(id=>/^envb26-\d{3}$/.test(id)&&Number(id.slice(-3))<95);
  return id?{card:c,number:Number(id.slice(-3))}:null;
 }).filter(Boolean);
}
function environmentBExamPresetPending(input){return environmentBExamCards(input).some(({card:c})=>!(c.tagPresets||[]).includes(ENV_B_EXAM_PRESET))}
function applyEnvironmentBExamSelection(input){
 for(const {card:c,number:n} of environmentBExamCards(input)){
  if(c.tagPresets.includes(ENV_B_EXAM_PRESET))continue;
  const tags=c.tags.filter(t=>!['テスト用','試験範囲'].includes(t));
  if(ENV_B_EXAM_CORE.has(n))tags.push('テスト用');
  if(!ENV_B_EXAM_OUTSIDE.has(n))tags.push('試験範囲');
  if(n===24)tags.push('計算補助');
  if(n===25)tags.push('出題未確定');
  c.tags=validateTags(tags);c.tagPresets=validateStringSet([...c.tagPresets,ENV_B_EXAM_PRESET],'分類の適用履歴');
 }
}
