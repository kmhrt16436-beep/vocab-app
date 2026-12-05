// Exact published-example updates only; preserve user edits, private images and other subjects.
function englishSceneImageKey(value){try{const url=new URL(value);return url.origin+url.pathname+url.hash}catch(e){return ''}}
function englishSceneWordKey(value){return value.normalize('NFKC').trim().toLowerCase()}
const ENGLISH_SCENE_BY_IMAGE=new Map(ENGLISH_SCENE_UPDATES.map(row=>[englishSceneWordKey(row[0])+'\0'+row[1],row]));
function englishSceneRow(fields){return ENGLISH_SCENE_BY_IMAGE.get(englishSceneWordKey(fields[0])+'\0'+englishSceneImageKey(fields[6]))}
function alignEnglishSceneExample(fields){
 const row=englishSceneRow(fields);
 if(!row||fields[4]!==row[2]||fields[5]!==row[3])return false;
 fields[4]=row[4];fields[5]=row[5];return true;
}
function englishSceneExamplesPending(input){
 if(!Array.isArray(input?.cards))return false;
 const vocabulary=new Set((input.folders||[defaultFolder()]).filter(f=>f.kind==='vocabulary').map(f=>f.id));
 return input.cards.some(c=>{if(!vocabulary.has(c.folderId||DEFAULT_FOLDER)||!Array.isArray(c.fields)||c.fields.length!==7)return false;const row=englishSceneRow(c.fields);return !!row&&c.fields[4]===row[2]&&c.fields[5]===row[3]});
}
