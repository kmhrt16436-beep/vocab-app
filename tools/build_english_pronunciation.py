"""Convert CMUdict ARPABET to broad American IPA; retain alternative readings."""
from pathlib import Path
import re,json,csv,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'study/english/pronunciation'
source=Path('/tmp/cmudict.dict')
vowels={'AA':'ɑː','AE':'æ','AH':'ʌ','AO':'ɔː','AW':'aʊ','AY':'aɪ','EH':'ɛ','ER':'ɝː','EY':'eɪ','IH':'ɪ','IY':'iː','OW':'oʊ','OY':'ɔɪ','UH':'ʊ','UW':'uː'}
cons=dict(zip('B CH D DH F G HH JH K L M N NG P R S SH T TH V W Y Z ZH'.split(),'b tʃ d ð f ɡ h dʒ k l m n ŋ p ɹ s ʃ t θ v w j z ʒ'.split()))
onsets={tuple(s.split()) for s in ['P R','B R','T R','D R','K R','G R','F R','TH R','SH R','P L','B L','K L','G L','F L','S L','S M','S N','S P','S T','S K','S W','T W','D W','K W','G W','TH W','S P R','S T R','S K R','S P L','S K L','S K W','P Y','B Y','K Y','G Y','F Y','V Y','M Y','HH Y']}
def ipa(phones):
 p=phones.split();vi=[i for i,x in enumerate(p) if x[-1:].isdigit()];stress={}
 for n,i in enumerate(vi):
  if len(vi)<2 or p[i][-1]=='0':continue
  prev=vi[n-1] if n else -1;cluster=[x.rstrip('012') for x in p[prev+1:i]];length=0
  for k in range(1,len(cluster)+1):
   if tuple(cluster[-k:]) in onsets or k==1 and cluster[-1]!='NG':length=k
  stress[0 if n==0 else i-length]='ˈ' if p[i][-1]=='1' else 'ˌ'
 result=''
 for i,x in enumerate(p):
  result+=stress.get(i,'');base=x.rstrip('012');st=x[-1] if x[-1:].isdigit() else ''
  result+=('i' if base=='IY' and st=='0' else 'u' if base=='UW' and st=='0' else 'ə' if base=='AH' and st=='0' else 'ɚ' if base=='ER' and st=='0' else vowels.get(base,cons.get(base,'')))
 return result
lex={}
for line in source.read_text().splitlines():
 if not line or line.startswith(';;;'):continue
 key,phones=line.split(' ',1);key=re.sub(r'\(\d+\)$','',key).lower();phones=phones.split('#')[0].strip()
 value=ipa(phones)
 if value and value not in lex.setdefault(key,[]):lex[key].append(value)
# Terms absent from CMUdict, contraction forms and pedagogical citation choices.
overrides={'webinar':['ˈwɛbɪnɑːɹ'],'togo':['tə ˈɡoʊ'],"i'll":['aɪl'],"you'd":['juːd'],"i'd":['aɪd'],"o's":['〈O〉z'],'-ing':['ɪŋ'],'-minded':['ˈmaɪndɪd'],'buffet':['bəˈfeɪ'],'transfer':['ˈtrænsfɝː','trænsˈfɝː'],'close':['kloʊs','kloʊz'],'a':['ə','eɪ'],'the':['ðə','ðiː'],'to':['tə','tuː'],'of':['əv'],'and':['ənd'],'for':['fɚ'],'your':['jɚ','jʊɹ'],'our':['aʊɚ'],'as':['əz','æz'],'some':['səm'],'that':['ðæt','ðət'],'have':['hæv','həv'],'has':['hæz','həz'],'can':['kæn','kən']}
overrides.update({
 'wheelbarrow':['ˈwiːlˌbɛɹoʊ'],'briefcase':['ˈbɹiːfkeɪs'],'restore':['ɹɪˈstɔːɹ'],
 'refurbish':['ɹɪˈfɝːbɪʃ'],'redecorate':['ˌɹiːˈdɛkəɹeɪt'],'remodel':['ɹɪˈmɑːdəl'],
 'directory':['dəˈɹɛktɚi','daɪˈɹɛktɚi'],'schedule':['ˈskɛdʒuːl'],'backup':['ˈbækʌp'],
 'generator':['ˈdʒɛnəɹeɪtɚ'],'culinary':['ˈkʌləneri','ˈkjuːləneri'],'locate':['ˈloʊkeɪt'],
 'accommodate':['əˈkɑːmədeɪt'],'operate':['ˈɑːpəɹeɪt'],'review':['ɹɪˈvjuː'],'corral':['kəˈɹæl']})
lex.update(overrides)
rows=list(csv.reader((ROOT/'TOEIC_images.csv').read_text(encoding='utf-8-sig').splitlines()))
for pack in ['toeic9-part7','part7-score-book']:rows += [c['fields'] for c in json.loads((ROOT/f'study/english/{pack}/cards.json').read_text())['cards']]
# Include the built-in starter cards as well as every published pack.
words=set()
for r in rows+[['submit'],['available'],['confirm'],['charge'],['issue'],['purchase']]:
 words.update(re.findall(r"[a-z]+(?:'[a-z]+)?",r[0].lower()))
missing=words-set(lex)-{'a','b','o','ing'}
assert not missing,missing
starter={w:lex[w] for w in sorted(words) if w in lex};starter.update(overrides)
OUT.mkdir(exist_ok=True,parents=True)
(OUT/'cmudict-ipa.json').write_text(json.dumps(lex,ensure_ascii=False,separators=(',',':'))+'\n')
(OUT/'starter-ipa.json').write_text(json.dumps(starter,ensure_ascii=False,indent=2)+'\n')
shutil.copy('/tmp/LICENSE',OUT/'CMUDICT-LICENSE.txt')
(OUT/'provenance.json').write_text(json.dumps({'source':'https://github.com/cmusphinx/cmudict','sourceFile':'cmudict.dict','sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'entries':len(lex),'starterEntries':len(starter),'publishedCards':len(rows),'notation':'Broad American IPA; lexical stress, rhotic vowels; phrase citation forms, not connected-speech transcription.'},indent=2)+'\n')
print(len(lex),'dictionary entries;',len(starter),'starter entries;',len(rows),'published cards covered')
