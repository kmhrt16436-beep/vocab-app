// Daily sets are grow-only: one card per calendar day, shared across devices and tags.
function emptyLearningHistory(){return {version:1,startedOn:today(),days:{}}}
function normalizeLearningHistory(raw,cards=[]){
 if(raw===undefined)return emptyLearningHistory();
 if(!raw||raw.version!==1||!validDate(raw.startedOn)||!raw.days||typeof raw.days!=='object'||Array.isArray(raw.days))throw Error('学習履歴の形式が不正です。');
 const aliases=new Map();for(const c of cards)for(const id of [c.id,...(c.mergedIds||[])])aliases.set(id,c.id);
 const days={};
 for(const date of Object.keys(raw.days).sort()){
  const row=raw.days[date];if(!validDate(date)||!row||typeof row.partial!=='boolean')throw Error('日別の学習履歴が不正です。');
  const words=validateStringSet(row.words,'英語の学習履歴').map(id=>aliases.get(id)||id),other=validateStringSet(row.other,'カードの学習履歴').map(id=>aliases.get(id)||id),wordIds=new Set(words);
  days[date]={words:[...wordIds].sort(),other:[...new Set(other)].filter(id=>!wordIds.has(id)).sort(),partial:row.partial};
 }
 return {version:1,startedOn:raw.startedOn,days};
}
function historyAdd(history,date,c,kind,partial=true){
 if(!validDate(date))return;
 const row=history.days[date]||(history.days[date]={words:[],other:[],partial}),key=kind==='vocabulary'?'words':'other';
 if(!row.words.includes(c.id)&&!row.other.includes(c.id)){row[key].push(c.id);row[key].sort()}
}
function collectLearningHistory(input){
 const history=normalizeLearningHistory(input.learningHistory,input.cards),kinds=new Map(input.folders.map(f=>[f.id,f.kind]));
 for(const c of input.cards){
  // Estimated scheduler dates are not evidence that a study session happened.
  if(c.memory.lastReviewed&&!c.memory.estimated)historyAdd(history,c.memory.lastReviewed,c,kinds.get(c.folderId));
  if((input.session.reviewCounts?.[c.id]||0)>0)historyAdd(history,input.session.date,c,kinds.get(c.folderId));
 }
 return normalizeLearningHistory(history,input.cards);
}
function recordLearningHistory(input,c){
 const history=collectLearningHistory(input),date=today(),kind=input.folders.find(f=>f.id===c.folderId)?.kind;
 historyAdd(history,date,c,kind,date<=history.startedOn);input.learningHistory=normalizeLearningHistory(history,input.cards);
}
function mergeLearningHistories(cards,...sources){
 const histories=sources.filter(Boolean).map(h=>normalizeLearningHistory(h,cards));
 if(!histories.length)return emptyLearningHistory();
 const startedOn=histories.map(h=>h.startedOn).sort()[0],days={};
 for(const date of [...new Set(histories.flatMap(h=>Object.keys(h.days)))].sort()){
  const rows=histories.map(h=>h.days[date]).filter(Boolean);
  days[date]={words:rows.flatMap(r=>r.words),other:rows.flatMap(r=>r.other),partial:rows.every(r=>r.partial)};
 }
 return normalizeLearningHistory({version:1,startedOn,days},cards);
}
let selectedHistoryMonth='';
function learningCountText(words,other){return (words||!other?words+'語':'')+(words&&other?'・':'')+(other?other+'枚':'')}
function renderLearningHistory(){
 if(activeTab!=='history')return;
 const history=collectLearningHistory(state),current=today().slice(0,7),months=[...new Set([current,...Object.keys(history.days).map(d=>d.slice(0,7))])].sort().reverse();
 if(!months.includes(selectedHistoryMonth))selectedHistoryMonth=current;
 const select=$('historyMonth');select.replaceChildren();for(const month of months){const option=el('option','',month.replace('-','年')+'月');option.value=month;select.append(option)}select.value=selectedHistoryMonth;
 const rows=Object.entries(history.days).filter(([date])=>date.startsWith(selectedHistoryMonth)).sort(([a],[b])=>b.localeCompare(a)),list=$('historyDays');list.replaceChildren();
 let words=0,other=0;for(const [date,row] of rows){
  words+=row.words.length;other+=row.other.length;
  const article=el('article','history-row'),time=el('time','',date.replace(/-/g,'/'));time.dateTime=date;const count=el('strong','',learningCountText(row.words.length,row.other.length));
  article.append(time,count);if(row.partial)article.append(el('span','badge','復元分を含む（少なくとも）'));list.append(article);
 }
 $('historySummary').textContent=`この月の記録：${learningCountText(words,other)}（延べ）・${rows.length}日`;
 if(!rows.length)list.append(el('p','muted','この月の学習記録はまだありません。'));
}
$('historyMonth').onchange=e=>{selectedHistoryMonth=e.target.value;renderLearningHistory()};
