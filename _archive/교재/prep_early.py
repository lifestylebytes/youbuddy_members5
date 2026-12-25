"""1~4기 early{N}.json 생성 + 발음(5·6기 포함) 채우기. 필요: espeakng-loader, phonemizer-fork"""
import json,re,sys
import build_book as B
import espeakng_loader
from phonemizer.backend.espeak.wrapper import EspeakWrapper
EspeakWrapper.set_library(espeakng_loader.get_library_path()); EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
from phonemizer import phonemize
V='aæɑɒɔəɛɜeɪiʊuʌoɐᵻɚ'
ON=['str','spr','skr','spl','skw','θr','ʃr','tʃ','dʒ','pr','br','tr','dr','kr','ɡr','fr','pl','bl','kl','ɡl','fl','sl','sp','st','sk','sm','sn','sw','tw','kw','kj','pj','bj','fj','hj','mj','vj']
def fix(s):
    out=[]
    for w in s.split():
        w=w.replace('ɹ','r').replace('ɚ','ər').replace('ɐ','ə').replace('ᵻ','ɪ').replace('ɾ','t').replace('ʔ','t').replace('n̩','ən').replace('l̩','əl').replace('oːr','ɔːr').replace('oːɹ','ɔːr').replace('ɜː','ɜːr').replace('ɜːrr','ɜːr').replace('əl','əl').replace('̩','')
        # 강세 기호를 음절 첫 자음 앞으로
        r=''
        for ch in w:
            if ch in 'ˈˌ':
                m=re.search('[^'+V+'ːˈˌ]*$',r); c=m.group(0); st=m.start()
                if st==0: r=ch+r
                else:
                    k=next((o for o in ON if c.endswith(o)),c[-1:]) 
                    if c.endswith('ŋ'): k=''
                    r=r[:len(r)-len(k)]+ch+k if k else r+ch
            else: r+=ch
        out.append(r)
    t=' '.join(out)
    t=re.sub(r'\b(ɪn|ɔn|ʌv|fɔːr|tə|wɪð|æt|frʌm)ðə\b',r'\1 ðə',t).replace('ərˈr','əˈr').replace('ər ˈr','ər ˈr')
    t=t.replace('rr','r')
    if ' ' in t and t.count('ˈ')>1:
        i=t.rindex('ˈ'); t=t[:i].replace('ˈ','ˌ')+t[i:]
    return '/'+t+'/'
SK={'TL;DR','DRI','FYI','ICYMI'}
MAN={'Heads-up':'/ˈhɛdz ʌp/','Wrap up':'/ˌræp ˈʌp/','TL;DR':'/ˌtiː ɛl ˌdiː ˈɑːr/','DRI':'/ˌdiː ɑːr ˈaɪ/','FYI':'/ˌɛf waɪ ˈaɪ/','ICYMI':'/ˌɪn keɪs jʊ ˈmɪst ɪt/','By EOD':'/baɪ ˌiː oʊ ˈdiː/','This is A from B':'/ˈðɪs ɪz/'}
def pron(words):
    todo=[w for w in words if w not in MAN]
    say=[re.sub(r"\bone's\b","one's",re.sub(r'\(.*?\)','',w)) for w in todo]
    ph=phonemize(say,language='en-us',backend='espeak',with_stress=True,strip=True)
    d={w:fix(p) for w,p in zip(todo,ph)}; d.update({w:MAN[w] for w in words if w in MAN}); return d
if __name__=='__main__':
    em=json.load(open('data/early_mains.json'))
    src={}
    for f in('early_a','early_b'):
        for l in open(f'data/{f}.txt',encoding='utf-8'):
            a=l.rstrip('\n').split('^')
            src[a[0]]=dict(en=a[1],pos=a[2],**{'def':a[3]},ex_en=a[4],ex_kr=a[5],syn=a[6].split(';'),nuance=a[7])
    later={}
    for n in range(5,12):
        for w in json.load(open(f'data/app{n}.json'))['ch']['weeks']:
            for d in w['days']:
                for x in d['words']: later[B.norm(x['en'])]=x
    n56={B.norm(l.split('^')[0]):l.rstrip('\n').split('^')[1] for l in open('data/nuance56.txt',encoding='utf-8')}
    need=[v['en'] for v in src.values()]
    for n in (5,6):
        for w in json.load(open(f'data/app{n}.json'))['ch']['weeks']:
            for d in w['days']:
                for x in d['words']: need.append(x['en'])
    pr=pron(sorted(set(need))); json.dump(pr,open('data/pron.json','w'),ensure_ascii=False,indent=0)
    def get(c,e):
        if c=='4' and e=='push back': return src['push back@4']
        if e in src: return src[e]
        x=dict(later[B.norm(e)]); k=B.norm(e)
        if k in n56: x['nuance']=n56[k]
        return x
    order2=['get the ball rolling','helter-skelter','in the grand scheme of things','on the surface','get a clear read on','bottleneck','hand off','out of scope','lag behind','might be redundant','key takeaway','for context','warrants further review','ease the load','build in buffer time','scramble','nitpick','skirt around','get traction','sharpen the focus','stalled out','fall through the cracks','push back gently','scope creep','fix at the root','too many stakeholders','see it through','kick the can down the road','go off on a tangent','false premise']
    assert set(order2)==set(em['2'])
    day3={}
    raw="context 29|in your next role 30|handoff notes 29|continued success 30|open items 29|best wishes 30|sign off 26|year-end tax adjustment 24|No further changes needed 26|iterate 26|to confirm 25|shake things up 23|deliverables 25|severance pay 24|stock options 24|clarify 25|by EOD 19|scope creep 23|proactivity 18|ownership 18|hard stop 19|behind schedule 19|This is, from 22|quick call 22|raise the bar 23|Is now a good time? 22|take the lead 16|on my radar 15|That's how the cookie crumbles 17|Noted 15|air quality 17|reconvene 16|Copy that 15|social battery 17|initiative 18|You're cutting off 16|dive into 12|wrap up 12|walk through 12|sync up 11|heads up 11|put through 10|would you 11|I'd appreciate 11|next steps 9|leave a message 10|look into 11|change in the timeline 11|get back to 10|run into 8|One thing to consider is 4|action items 9|From my perspective 4|tight deadlines 5|tackle 8|work around 8|FYI 9|prioritizing 5|bandwidth 5|That reminds me 3|hand off 1|loop in 2|touch base 2|follow up 2|I've been meaning to 3|Same old, same old 3|by any chance 1|I might be wrong 4|out of scope 1"
    for t in raw.split('|'):
        a,b=t.rsplit(' ',1); day3[a]=int(b)
    assert set(day3)==set(em['3']),set(day3)^set(em['3'])
    order={'1':em['1'],'2':order2,'3':sorted(em['3'],key=lambda e:day3[e]),'4':em['4']}
    for c,lst in order.items():
        xs=[get(c,e) for e in lst]; days=[]
        for i in range(0,len(xs),3):
            g=xs[i:i+3]; days.append({'day':i//3+1,'title':f'표현 {i+1}~{i+len(g)}','goal_en':'','goal_kr':'','words':g})
        json.dump({'weeks':[{'n':1,'title':'','subtitle':f'하루 한두 개씩 모은 표현 {len(xs)}개' if c!='4' else f'20일 동안 모은 표현 {len(xs)}개','days':days,'early':1}]},open(f'data/early{c}.json','w',encoding='utf-8'),ensure_ascii=False)
        print(c,len(xs),len(days))
    import random; random.seed(3); print([(k,pr[k]) for k in random.sample(sorted(pr),45)])
