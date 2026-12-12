// Broad American IPA. Only a static dictionary is fetched; card text is never sent.
const IPA_READINGS={
 'implement':{noun:'ˈɪmpləmənt',verb:'ˈɪmpləmɛnt'},'transfer':{noun:'ˈtrænsfɝː',verb:'ˈtrænsfɝː'},'record':{noun:'ˈɹɛkɚd',verb:'ɹɪˈkɔːɹd'},'present':{noun:'ˈpɹɛzənt',adjective:'ˈpɹɛzənt',verb:'pɹɪˈzɛnt'},
 'object':{noun:'ˈɑːbdʒɛkt',verb:'əbˈdʒɛkt'},'permit':{noun:'ˈpɝːmɪt',verb:'pɚˈmɪt'},'produce':{noun:'ˈpɹoʊduːs',verb:'pɹəˈduːs'},
 'conduct':{noun:'ˈkɑːndʌkt',verb:'kənˈdʌkt'},'content':{noun:'ˈkɑːntɛnt',adjective:'kənˈtɛnt'},'contract':{noun:'ˈkɑːntɹækt',verb:'kənˈtɹækt'},
 'project':{noun:'ˈpɹɑːdʒɛkt',verb:'pɹəˈdʒɛkt'},'progress':{noun:'ˈpɹɑːɡɹɛs',verb:'pɹəˈɡɹɛs'},'refuse':{noun:'ˈɹɛfjuːs',verb:'ɹɪˈfjuːz'},
 'close':{adjective:'kloʊs',verb:'kloʊz'},'use':{noun:'juːs',verb:'juːz'},'live':{verb:'lɪv',adjective:'laɪv'},
 'lead':{verb:'liːd',noun:'liːd'},'read':{verb:'ɹiːd'},'wind':{noun:'wɪnd',verb:'waɪnd'},'tear':{noun:'tɪɹ',verb:'tɛɹ'},
 'increase':{noun:'ˈɪnkɹiːs',verb:'ɪnˈkɹiːs'},'decrease':{noun:'ˈdiːkɹiːs',verb:'dɪˈkɹiːs'},'import':{noun:'ˈɪmpɔːɹt',verb:'ɪmˈpɔːɹt'},'export':{noun:'ˈɛkspɔːɹt',verb:'ɪkˈspɔːɹt'}
};
let fullIpaDictionary=null,ipaDictionaryRequest=null,ipaDictionaryFailed=false;
function ipaKey(text){return text.normalize('NFKC').replace(/’/g,"'").trim()}
function ipaPartOfSpeech(meaning){return /^名[）詞]/.test(meaning)?'noun':/^動[）詞]/.test(meaning)?'verb':/^形[）容]/.test(meaning)?'adjective':''}
function ipaWord(word,front,meaning,lexicon){
 const key=word.toLowerCase(),single=ipaKey(front).toLowerCase()===key,part=ipaPartOfSpeech(meaning);
 if(single){
  if(key==='lead'&&/鉛/.test(meaning))return 'lɛd';
  if(key==='read'&&/過去|読んだ/.test(meaning))return 'ɹɛd';
  if(key==='minute'&&/微細|微小|細か/.test(meaning))return 'maɪˈnuːt';
  if(key==='buffet')return /殴|打撃/.test(meaning)?'ˈbʌfɪt':'bəˈfeɪ';
  if(IPA_READINGS[key]?.[part])return IPA_READINGS[key][part];
 }
 if(key==='record'&&/track record/i.test(front))return 'ˈɹɛkɚd';
 if(key==='close'&&/close to home/i.test(front))return 'kloʊs';
 const values=IPA_STARTER[key]||lexicon[key];return values?(single?[...new Set(values)].join(' ｜ '):values[0]):null;
}
function englishIpa(front,meaning='',lexicon=fullIpaDictionary||IPA_STARTER){
 const text=ipaKey(front);if(!/[A-Za-z]/.test(text)||/[0-9]/.test(text))return null;const tokens=text.match(/-ing\b|-minded\b|[A-Za-z]+(?:'[A-Za-z]+)?|\.{3}|…|[~～]|[^\x00-\x7F\s]+|[\/()[\]+]/g)||[];
 let missing=false;const parts=tokens.map(word=>{
  if(/^[ABO](?:'s)?$/.test(word)&&tokens.length>1)return '〈'+word+'〉';
  if(/^[~～…]$|^\.{3}$/.test(word))return '…';
  if(word==='/')return '｜';
  if(/^[()[\]+]$/.test(word))return word==='+'?'＋':word;
  if(/[^\x00-\x7F]/.test(word))return '〈'+word+'〉';
  const value=ipaWord(word,text,meaning,lexicon);if(!value)missing=true;return value||'';
 });
 return missing||!parts.length?null:parts.join(' ').replace(/\( /g,'(').replace(/ \)/g,')').replace(/\[ /g,'[').replace(/ \]/g,']');
}
// Match the learning-symbol inventory at basic.linkage-club.com/hatuonkigo.
// Keep American post-vocalic r: this changes notation, not the selected accent.
function linkagePronunciation(ipa){
 if(!ipa)return null;
 return ipa.replace(/ɝː|ɝ|ɚ|aɪ|aʊ|eɪ|ɔɪ|oʊ|tʃ|dʒ|ɪ|ɛ|ʊ|ɹ|ɡ/g,s=>({'ɝː':'əːr','ɝ':'əːr','ɚ':'ər','aɪ':'ai','aʊ':'au','eɪ':'ei','ɔɪ':'ɔi','oʊ':'ou','tʃ':'ʧ','dʒ':'ʤ','ɪ':'i','ɛ':'e','ʊ':'u','ɹ':'r','ɡ':'g'}[s]));
}
function englishPronunciation(front,meaning='',lexicon=fullIpaDictionary||IPA_STARTER){return linkagePronunciation(englishIpa(front,meaning,lexicon))}
function updatePronunciationNode(node){
 const value=englishPronunciation(node.dataset.front,node.dataset.meaning);
 node.textContent=value?'['+value+']':ipaDictionaryFailed?'発音記号を取得できません。再接続後に確認できます。':fullIpaDictionary?'発音辞書に未収録':'発音記号を読み込み中…';
 if(!value&&!fullIpaDictionary&&!ipaDictionaryFailed)loadIpaDictionary();
}
function loadIpaDictionary(){
 if(ipaDictionaryRequest)return ipaDictionaryRequest;
 ipaDictionaryRequest=(async()=>{
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),30000);
  try{const response=await fetch('./study/english/pronunciation/cmudict-ipa.json',{signal:controller.signal});if(!response.ok)throw Error('dictionary');const data=await response.json();if(!data||!Array.isArray(data.hello))throw Error('dictionary');fullIpaDictionary=data;ipaDictionaryFailed=false}
  catch{ipaDictionaryFailed=true}finally{clearTimeout(timeout);document.querySelectorAll('.pronunciation').forEach(updatePronunciationNode)}
 })();return ipaDictionaryRequest;
}
function appendPronunciation(parent,c){
 if(folderInfo(c.folderId).kind!=='vocabulary')return;
 const node=el('span','pronunciation');node.lang='en-fonipa';node.dataset.front=c.fields[0];node.dataset.meaning=c.fields[1];
 node.title='参考サイトに合わせた学習用の発音記号。米語のrは残します。熟語は各語の基本発音です。〈A〉などは構文記号です。';node.setAttribute('aria-label','発音記号');
 const heading=parent.querySelector('.word,.back-word,strong');if(heading)heading.after(node);else parent.append(node);updatePronunciationNode(node);
}
window.addEventListener('online',()=>{if(ipaDictionaryFailed){ipaDictionaryFailed=false;ipaDictionaryRequest=null;document.querySelectorAll('.pronunciation').forEach(updatePronunciationNode)}});
