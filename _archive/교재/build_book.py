#!/usr/bin/env python3
"""유비챌 표현집 생성기.
  python3 build_book.py archive   기수 순서 (아카이빙용)
  python3 build_book.py theme     상황별 (판매용. data/plan.txt 배정 + quiz1~4.txt + nuance56.txt)
데이터: data/app{N}.json (5~11기 앱 추출), data/early{N}.json (1~4기, 같은 형식)
"""
import json, re, sys, os, html, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
PH = {'someone', "someone's", "one's", 'something', 'your', "you", "somebody"}
COHORT_META = {2: '2026.01', 3: '2026.02',  5: '2026.04', 6: '2026.06', 7: '2026.07',
               8: '2026.08', 9: '2026.09', 10: '2026.10', 11: '2026.11'}


def clean(s):
    if not isinstance(s, str):
        return s
    s = s.replace('\u26a0\ufe0f', '').replace('\u26a0', '')
    return re.sub(r'\s*,\s*,', ',', re.sub(r'  +', ' ', s.replace('\u2014', ', ').replace('\u2013', '-').replace(' ,', ','))).strip()


def norm(en):
    s = re.sub(r'\(.*?\)', '', en.lower())
    s = re.sub(r"[^a-z' ]", ' ', s)
    s = re.sub(r'\b(circling)\b', 'circle', s)
    toks = [t for t in s.split() if t not in ('a', 'an', 'the', 'it', 'for', 'now')]
    toks = [re.sub(r"(ies)$", 'y', t) for t in toks]
    toks = [t[:-1] if len(t) > 4 and t.endswith('s') and not t.endswith("'s") and not t.endswith('ss') else t for t in toks]
    return ' '.join(toks)


def load():
    pr = json.load(open(os.path.join(D, 'pron.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'pron.json')) else {}
    cohorts = {}
    for n in range(1, 12):
        for name in (f'app{n}.json', f'early{n}.json'):
            p = os.path.join(D, name)
            if os.path.exists(p):
                d = json.load(open(p, encoding='utf-8'))
                ch = d.get('ch', d)
                cohorts[n] = ch['weeks']
                break
    for n, weeks in cohorts.items():
        for w in weeks:
            for k in ('title', 'subtitle'):
                w[k] = clean(w.get(k, ''))
            for dy in w['days']:
                for k in ('title', 'goal_en', 'goal_kr'):
                    dy[k] = clean(dy.get(k, ''))
                for x in dy['words']:
                    for k in list(x.keys()):
                        if isinstance(x[k], str):
                            x[k] = clean(x[k])
                    x['syn'] = [clean(s) for s in (x.get('syn') or [])]
                    x['_c'] = n
                    if not x.get('pron'):
                        x['pron'] = pr.get(x['en'], '')
    return cohorts


def repeat_counts(cohorts):
    seen = {}
    for n, weeks in cohorts.items():
        for w in weeks:
            for dy in w['days']:
                for x in dy['words']:
                    seen.setdefault(norm(x['en']), set()).add(n)
    return seen


IRR = {'go': 'go|goes|going|went|gone', 'get': 'get|gets|getting|got|gotten', 'take': 'take|takes|taking|took|taken',
       'give': 'give|gives|giving|gave|given', 'fall': 'fall|falls|falling|fell|fallen', 'make': 'make|makes|making|made',
       'leave': 'leave|leaves|leaving|left', 'hang': 'hang|hangs|hanging|hung', 'catch': 'catch|catches|catching|caught',
       'stand': 'stand|stands|standing|stood', 'have': "have|has|had|having|'ve got|got", 'sweep': 'sweep|sweeps|sweeping|swept',
       'hold': 'hold|holds|holding|held', 'keep': 'keep|keeps|keeping|kept', 'bring': 'bring|brings|bringing|brought',
       'throw': 'throw|throws|throwing|threw|thrown', 'draw': 'draw|draws|drawing|drew|drawn', 'eat': 'eat|eats|eating|ate|eaten',
       'run': 'run|runs|running|ran', 'buy': 'buy|buys|buying|bought', 'sing': 'sing|sings|singing|sang|sung',
       'hit': 'hit|hits|hitting', 'cut': 'cut|cuts|cutting', 'put': 'put|puts|putting', 'set': 'set|sets|setting',
       'be': "be|is|are|was|were|been|being|am|'m|'re|'s", 'do': 'do|does|did|doing|done', 'see': 'see|sees|saw|seen|seeing',
       'head': 'head|heads|headed|heading', 'pay': 'pay|pays|paid|paying', 'lay': 'lay|lays|laid|laying', 'stick': 'stick|sticks|stuck|sticking',
       'shoot': 'shoot|shoots|shot|shooting', 'burn': 'burn|burns|burned|burnt|burning', 'meet': 'meet|meets|met|meeting',
       'read': 'read|reads|reading', 'hedge': 'hedge|hedges|hedged|hedging', 'ride': 'ride|rode', 'wear': 'wear|wears|wore|worn|wearing',
       'bite': 'bite|bit|bites|biting', 'drive': 'drive|drives|drove|driven|driving', 'tee': 'tee|tees|teed|teeing', 'win': 'win|won|wins',
       'ship': 'ship|ships|shipped|shipping', 'spin': 'spin|spun|spins|spinning', 'dig': 'dig|dug', 'beat': 'beat|beats|beating',
       'blow': 'blow|blew|blown', 'break': 'break|breaks|broke|broken|breaking', 'speak': 'speak|spoke', 'sell': 'sell|sold', 'tell': 'tell|told',
       'lose': 'lose|lost|loses|losing', 'find': 'find|found', 'think': 'think|thought|thinking', 'pull': 'pull|pulls|pulled|pulling', 'step': 'step|steps|stepped|stepping'}
SPECIAL = {'Give time back': 'give you 10 minutes back', 'Head something off': 'headed off', 'This is A from B': 'this is Minji from the Strategy team'}
ANY = r"[\w'’]+(?:\s[\w'’]+){0,2}"


def blank(ex, en):
    """예문에서 표현 자리를 빈칸으로. 못 찾으면 None."""
    en = SPECIAL.get(en, en)
    i = ex.lower().find(en.lower().strip())
    if i >= 0:
        return ex[:i], ex[i:i + len(en.strip())], ex[i + len(en.strip()):]
    toks = [t for t in re.split(r"[\s-]+", re.sub(r'\(.*?\)', '', en)) if t]
    parts = []
    for i, t in enumerate(toks):
        tl = t.lower().strip('.,!?')
        if tl in PH or tl in ('it', 'this', 'that'):
            parts.append(ANY)
        elif tl in ('a', 'an', 'the'):
            parts.append(r"(?:a|an|the|one|some|my|our|your|this)")
        elif tl in IRR:
            parts.append('(?:' + IRR[tl].replace("'", "['’]") + ')')
        else:
            core = re.sub(r"[^a-z'’]", '', tl)
            stem = core[:max(3, len(core) - 2)] if len(core) > 4 else core
            parts.append(re.escape(stem).replace("'", "['’]") + r"[\w'’]*")
    for sep in (r"[\s-]+", r"[\s-]+(?:[\w'’]+\s){0,3}?"):
        m = re.search(r"(?<![\w])" + sep.join(parts), ex, flags=re.I)
        if m:
            return ex[:m.start()], ex[m.start():m.end()], ex[m.end():]
    return None


E = html.escape


def css():
    return '''
@page{size:437pt 612pt;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Noto Sans CJK KR",sans-serif;color:#232323;font-size:8.6pt;line-height:1.55;word-break:keep-all;overflow-wrap:anywhere}
.pg{width:437pt;height:612pt;padding:26pt 34pt 30pt;position:relative;page-break-after:always;background:#FBF8F3;overflow:hidden}
.in{height:548pt;overflow:hidden;font-size:calc(1em*var(--s,1))}
.run{display:flex;justify-content:space-between;font-size:6.6pt;letter-spacing:2pt;font-weight:700;color:#8a8a8a;border-bottom:1.2pt solid #232323;padding-bottom:6pt}
.tab{position:absolute;left:0;width:9pt;height:74pt;background:var(--c,#F3589B)}
.pg.r .tab{left:auto;right:0}
.dh{display:flex;align-items:flex-end;justify-content:space-between;margin-top:8pt}
.dn{font-size:8pt;font-weight:900;letter-spacing:2pt}.dn b{font-size:21pt;letter-spacing:-.5pt;margin-left:5pt;color:var(--c,#F3589B)}
.dt{font-size:13pt;font-weight:900;letter-spacing:-.4pt;margin-top:2pt}
.dg{font-size:7.6pt;color:#777;text-align:right;line-height:1.45;max-width:190pt}
.w{margin-top:.9em;border-top:1.2pt solid #232323;padding-top:.65em}
.wh{display:flex;align-items:baseline}
.no{width:15pt;height:15pt;background:#232323;color:#fff;font-size:8pt;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:7pt;flex:none;position:relative;top:-2pt}
.en{font-family:"DejaVu Serif",serif;font-size:1.68em;font-weight:700;letter-spacing:-.4pt;line-height:1.2}
.en.lg{font-size:1.4em}
.pr{font-size:.84em;color:#999;margin-left:8pt;white-space:nowrap}
.rp{margin-left:auto;font-size:6.6pt;font-weight:900;border:1pt solid var(--c,#F3589B);color:var(--c,#F3589B);padding:1pt 5pt;white-space:nowrap;position:relative;top:-2pt}
.df{font-size:1.05em;font-weight:700;margin-top:.1em}
.ex{background:#fff;border-left:3pt solid var(--c,#F3589B);padding:.45em 9pt;margin-top:.45em}
.ex .e{font-size:1.08em;font-weight:700;line-height:1.45}.ex .k{font-size:.9em;color:#666;margin-top:1pt}
mark{background:var(--m,#FFC9DF);color:inherit;padding:0 1.5pt}
.lb{font-size:6.6pt;font-weight:900;letter-spacing:1.4pt;color:var(--c,#F3589B);margin-top:.5em}
.nu{font-size:.93em;line-height:1.5}
.sy{font-size:.88em;color:#555;margin-top:.25em}.sy b{color:#232323}
.sec{margin-top:1.3em;display:flex;align-items:center}
.sec span{background:#232323;color:#fff;font-size:7.4pt;font-weight:900;letter-spacing:1.6pt;padding:3pt 8pt;white-space:nowrap}
.sec i{font-style:normal;font-size:7.6pt;color:#777;margin-left:8pt}
.q{margin-top:.75em;font-size:1.02em;line-height:1.55}
.q .n{font-weight:900;color:var(--c,#F3589B);margin-right:5pt}
.q .k{display:block;font-size:.86em;color:#777;margin-left:13pt}
.bl{display:inline-block;min-width:80pt;border-bottom:1pt solid #232323;height:10pt;vertical-align:baseline}
.mt{display:grid;grid-template-columns:1fr 1fr 1fr;gap:7pt;margin-top:.7em}
.mt div{background:#fff;border:1pt solid #232323;padding:5pt 7pt 14pt;font-size:.92em}
.mt small{display:block;font-size:6.4pt;color:#999;font-weight:700;letter-spacing:.8pt}
.my{margin-top:.6em;background:#fff;border:1.2pt solid #232323;padding:.55em 10pt .7em}
.my .p{font-size:.98em;font-weight:900}.my .p span{font-weight:500;color:#777;font-size:.9em;margin-left:6pt}
.ln{border-bottom:.7pt solid #c9c2b8;height:1.75em}
.chk{display:flex;gap:14pt;font-size:7.6pt;font-weight:700;margin-top:1em}
.chk i{display:inline-block;width:8pt;height:8pt;border:1pt solid #232323;margin-right:4pt;vertical-align:-1pt}
.fo{position:absolute;bottom:11pt;font-size:7pt;font-weight:700;color:#8a8a8a;left:34pt}.pg.r .fo{left:auto;right:34pt}
.cover{background:#232323;color:#fff;padding:60pt 40pt}
.cover .b{font-size:8pt;letter-spacing:4pt;font-weight:700;color:#F3589B}
.cover h1{font-size:40pt;line-height:1.2;font-weight:900;letter-spacing:-1.5pt;margin-top:96pt}
.cover h1 em{font-style:normal;color:#F3589B}
.cover p{font-size:11pt;line-height:1.7;margin-top:22pt;color:#ddd}
.cover .ft{position:absolute;left:40pt;right:40pt;bottom:44pt;border-top:1pt solid #555;padding-top:12pt;font-size:8pt;letter-spacing:2pt;color:#aaa;display:flex;justify-content:space-between}
.part{background:var(--c,#F3589B);color:#fff;padding:70pt 40pt}
.part .b{font-size:8pt;letter-spacing:4pt;font-weight:700}
.part h2{font-size:38pt;font-weight:900;letter-spacing:-1pt;margin-top:110pt;line-height:1.2}
.part .wk{margin-top:26pt;font-size:10.5pt;line-height:2;font-weight:700}
.part .wk span{display:inline-block;width:56pt;font-size:7.4pt;letter-spacing:1.6pt;opacity:.85}
h3.t{font-size:20pt;font-weight:900;letter-spacing:-.5pt;margin-top:18pt}
.how{margin-top:16pt}
.how div{display:flex;padding:9pt 0;border-top:1pt solid #232323;font-size:9.4pt;line-height:1.6}
.how b{width:26pt;flex:none;color:#F3589B;font-weight:900}
.toc div{display:flex;justify-content:space-between;border-top:1pt solid #232323;padding:7pt 0;font-size:9.6pt;font-weight:700}
.toc div small{font-weight:500;color:#777;margin-left:8pt;font-size:8pt}
.ix{height:500pt;column-fill:auto;columns:3;column-gap:14pt;font-size:7pt;line-height:1.75;margin-top:10pt}
.ix div{display:flex;justify-content:space-between;break-inside:avoid}.ix span{color:#999;margin-left:4pt;white-space:nowrap}
.ops{font-size:.92em;color:#444;margin-left:13pt;margin-top:2pt}.ops span{margin-right:12pt;display:inline-block}
.my .h{font-size:.84em;color:var(--c,#F3589B);font-weight:700;margin-top:1pt}
.pl{margin-top:10pt}.pl div{display:flex;align-items:baseline;border-top:.8pt solid #c9c2b8;padding:3.1pt 0;font-size:8.2pt;font-weight:700;line-height:1.3}
.pl.tight{margin-top:5pt}.pl.tight div{padding:1.1pt 0;font-size:7.4pt;line-height:1.22}.pl.tight small{font-size:6pt}
.pl b{width:28pt;flex:none;color:var(--c,#F3589B);font-weight:900;font-size:7.4pt}.pl span{flex:1}.pl small{display:block;font-size:6.6pt;color:#888;font-weight:500}.pl i{font-style:normal;color:#999;font-size:7pt}
.an{margin-top:8pt;font-size:6.5pt;line-height:1.4}.an div{display:flex;border-top:.6pt solid #d8d2c8;padding:2pt 0}.an b{width:24pt;flex:none;color:#F3589B}
.ix h4{font-size:9pt;font-weight:900;color:#F3589B;margin-top:5pt;break-after:avoid}
'''


FIT_JS = '''<script>
for(const el of document.querySelectorAll('.in')){if(el.style.getPropertyValue('--s')){if(el.scrollHeight>el.clientHeight+1||[...el.querySelectorAll('.ix')].some(x=>x.scrollWidth>x.clientWidth+2))el.setAttribute('data-over','1');continue;}let s=1.24;el.style.setProperty('--s',s);while(el.scrollHeight>el.clientHeight+1&&s>0.74){s-=0.02;el.style.setProperty('--s',s)}
 if(el.scrollHeight>el.clientHeight+1)el.setAttribute('data-over','1')}
document.title='over:'+document.querySelectorAll('[data-over]').length;
</script>'''


def day_pages(dy, daynum, run_left, color, mark, rep, pno):
    words = dy['words']
    L = [f'<div class="pg" style="--c:{color};--m:{mark}"><div class="tab" style="top:92pt"></div><div class="in">'
         f'<div class="run"><span>YOUBUDDY BUSINESS ENGLISH</span><span>{E(run_left)}</span></div>'
         f'<div class="dh"><div><div class="dn">DAY<b>{daynum:02d}</b></div><div class="dt">{E(dy["title"])}</div></div>'
         f'<div class="dg">{E(dy.get("goal_kr",""))}<br>{E(dy.get("goal_en",""))}</div></div>']
    blanks = []
    for i, x in enumerate(words, 1):
        b = blank(x['ex_en'], x['en'])
        blanks.append(b)
        exh = (E(b[0]) + '<mark>' + E(b[1]) + '</mark>' + E(b[2])) if b else E(x['ex_en'])
        n = len(rep.get(norm(x['en']), ()))
        rp = f'<span class="rp">{n}번 나온 표현</span>' if n >= 2 else ''
        pr = f'<span class="pr">{E(x["pron"])}</span>' if x.get('pron') else ''
        lg = ' lg' if len(x['en']) > 22 else ''
        syn = ' · '.join(E(s) for s in x['syn'][:3])
        L.append(f'<div class="w"><div class="wh"><span class="no">{i}</span><span class="en{lg}">{E(x["en"])}</span>{pr}{rp}</div>'
                 f'<div class="df">{E(x["def"])}</div>'
                 f'<div class="ex"><div class="e">{exh}</div><div class="k">{E(x["ex_kr"])}</div></div>'
                 f'<div class="lb">이럴 때 써요</div><div class="nu">{E(x.get("nuance",""))}</div>'
                 + (f'<div class="sy"><b>비슷한 말</b> {syn}</div>' if syn else '') + '</div>')
    L.append(f'</div><div class="fo">{pno}</div></div>')

    k = daynum % 3
    order = list(range(len(words)))
    order = order[k % len(order):] + order[:k % len(order)]
    R = [f'<div class="pg r" style="--c:{color};--m:{mark}"><div class="tab" style="top:92pt"></div><div class="in">'
         f'<div class="run"><span>DAY {daynum:02d} · {E(dy["title"])}</span><span>혼자 퀴즈 · 내 문장</span></div>'
         '<div class="sec" style="margin-top:14pt"><span>혼자 퀴즈 A</span><i>왼쪽 장을 가리고, 빈칸에 오늘 표현을 써요</i></div>']
    for j, i in enumerate(order, 1):
        x, b = words[i], blanks[i]
        if b:
            R.append(f'<div class="q"><span class="n">{j}</span>{E(b[0])}<span class="bl"></span>{E(b[2])}<span class="k">{E(x["ex_kr"])}</span></div>')
        else:
            R.append(f'<div class="q"><span class="n">{j}</span><span class="bl" style="min-width:150pt"></span><span class="k">{E(x["def"])} · {E(x["ex_kr"])}</span></div>')
    order2 = order[1:] + order[:1]
    R.append('<div class="sec"><span>혼자 퀴즈 B</span><i>비슷한 말을 보고, 오늘 표현으로 바꿔 써요</i></div><div class="mt">')
    for i in order2:
        x = words[i]
        s = x['syn'][0] if x['syn'] else x['def']
        R.append(f'<div><small>비슷한 말</small>{E(s)}</div>')
    R.append('</div>')
    R.append('<div class="sec"><span>내 문장 만들기</span><i>내 업무의 사람·숫자·날짜를 넣어야 내 말이 돼요</i></div>')
    for x in words:
        R.append(f'<div class="my"><div class="p">{E(x["en"])}<span>{E(x["def"])}</span></div><div class="ln"></div><div class="ln"></div><div class="ln"></div></div>')
    R.append('<div class="chk"><span><i></i>소리 내서 3번 읽었어요</span><span><i></i>외웠어요</span><span><i></i>실제로 써먹었어요</span></div>')
    R.append(f'</div><div class="fo">{pno+1}</div></div>')
    return ''.join(L) + ''.join(R)


PAL = [('#F3589B', '#FFC9DF'), ('#2F6BFF', '#CFE0FF'), ('#E2602B', '#FFD9C7'), ('#1F8A70', '#C9EEDF'), ('#7A4BD6', '#E2D6FB'),
       ('#C7851B', '#F7E3BD'), ('#D23F57', '#FAD1D8'), ('#2C7DA0', '#CDE7F2'), ('#5B7F2B', '#DCEBC4'), ('#B0489C', '#F3D3EC'), ('#3D4F8F', '#D5DCF5')]


def front(title_html, sub, edition, total_words, total_days):
    return (f'<div class="pg cover"><div class="b">YOUBUDDY BUSINESS ENGLISH</div><h1>{title_html}</h1><p>{sub}</p>'
            f'<div class="ft"><span>{edition}</span><span>{total_words} EXPRESSIONS · {total_days} DAYS</span></div></div>'
            '<div class="pg r"><div class="in"><div class="run"><span>HOW TO USE</span><span>이렇게 쓰면 좋아요</span></div>'
            '<h3 class="t">하루 두 쪽,<br>표현 세 개</h3><div class="how">'
            '<div><b>01</b><span>왼쪽 장에서 오늘 표현 세 개를 읽어요. 뜻보다 "이럴 때 써요"를 천천히 읽어 주세요. 언제 꺼내는 말인지가 적혀 있어요.</span></div>'
            '<div><b>02</b><span>예문은 소리 내서 세 번. 눈으로만 읽으면 회의에서 안 나와요.</span></div>'
            '<div><b>03</b><span>왼쪽 장을 손으로 가리고 오른쪽 혼자 퀴즈를 풀어요. 정답은 왼쪽 장에 그대로 있어요.</span></div>'
            '<div><b>04</b><span>내 문장 칸은 꼭 채워요. 내 업무의 사람, 숫자, 날짜를 넣어서 한 줄만 써도 그 표현은 내 것이 돼요.</span></div>'
            '<div><b>05</b><span>실제 메일이나 회의에서 한 번 썼으면 "실제로 써먹었어요"에 체크해요. 이 칸이 제일 중요해요.</span></div>'
            '<div><b>06</b><span>"N번 나온 표현" 표시는 유비챌에서 여러 번 뽑힌 표현이에요. 그만큼 자주 쓰인다는 뜻이니 먼저 챙기세요.</span></div>'
            '</div></div><div class="fo">2</div></div>')


def index_pages(entries, pno):
    merged = {}
    for en, p in entries:
        merged.setdefault(en.lower(), [en, []])[1].append(p)
    entries = sorted(merged.values(), key=lambda e: re.sub(r'[^a-z]', '', e[0].lower()))
    out, per = [], 99
    for s in range(0, len(entries), per):
        chunk = entries[s:s + per]
        h = ['<div class="pg"><div class="in" style="--s:1"><div class="run"><span>INDEX</span><span>A to Z 찾아보기</span></div><div class="ix">']
        last = ''
        for en, ps in chunk:
            c = re.sub(r'[^a-z]', '', en.lower())[:1].upper()
            if c != last:
                h.append(f'<h4>{c}</h4>'); last = c
            h.append(f'<div>{E(en)}<span>{", ".join(str(p) for p in ps)}</span></div>')
        h.append(f'</div></div><div class="fo">{pno}</div></div>')
        out.append(''.join(h)); pno += 1
    return ''.join(out)


def build_archive(cohorts, rep):
    body, toc, idx = [], [], []
    pno = 4  # 표지1 사용법2 목차3
    daynum = 0
    nwords = sum(len(dy['words']) for w in sum(cohorts.values(), []) for dy in w['days'])
    ndays = sum(len(w['days']) for w in sum(cohorts.values(), []))
    for n in sorted(cohorts):
        color, mark = PAL[(n - 1) % len(PAL)]
        weeks = cohorts[n]
        if pno % 2 == 1:
            pass
        toc.append((f'{n}기', COHORT_META.get(n, ''), pno))
        wk = ''.join((f'<div>{E(w["subtitle"])}</div>' if w.get('early') else f'<div><span>WEEK {i}</span>{E(w.get("subtitle") or w.get("title") or "")}</div>') for i, w in enumerate(weeks, 1))
        body.append(f'<div class="pg part" style="--c:{color}"><div class="b">YOUBUDDY CHALLENGE{" · " + COHORT_META[n] if n in COHORT_META else ""}</div><h2>{n}기</h2><div class="wk">{wk}</div></div>')
        pno += 1
        body.append(f'<div class="pg" style="background:#232323"></div>') if pno % 2 == 1 else None
        if pno % 2 == 1:
            pno += 1
        for wi, w in enumerate(weeks, 1):
            for dy in w['days']:
                daynum += 1
                run = f'{n}기' if w.get('early') else f'{n}기 · WEEK {wi} · {w.get("subtitle") or w.get("title") or ""}'
                body.append(day_pages(dy, daynum, run, color, mark, rep, pno))
                for x in dy['words']:
                    idx.append((x['en'], pno))
                pno += 2
    tocs = ''.join(f'<div><span>{a}<small>{b}</small></span><span>P.{p}</span></div>' for a, b, p in toc) + f'<div><span>A to Z 찾아보기</span><span>P.{pno}</span></div>'
    tochtml = f'<div class="pg"><div class="in"><div class="run"><span>CONTENTS</span><span>목차</span></div><h3 class="t">기수 순서로 보기</h3><div class="toc" style="margin-top:16pt">{tocs}</div></div><div class="fo">3</div></div>'
    lo, hi = min(cohorts), max(cohorts)
    fr = front('유비챌<br><em>표현 아카이브</em>', f'유비챌 {lo}기부터 {hi}기까지,<br>매일 세 개씩 쌓아 온 표현을 순서대로 모았어요.', f'ARCHIVE · {lo}~{hi}기', nwords, ndays)
    return fr + tochtml + ''.join(b for b in body if b) + index_pages(idx, pno)


MERGE = {'Get the green light': ['Greenlight'], 'Scope creep': ['Requirements creep'], 'North star': ['True north'], 'Set in stone': ['Not set in stone'],
         'Band-aid solution': ['Band-aid fix'], 'Fall through the cracks': ['Slip through the cracks'], 'Cross the finish line': ['Across the finish line'],
         'Sanity check': ['Quick sanity check'], 'Get your ducks in a row': ['Ducks in a row'], 'Red flag': ['Raise a red flag'], 'Push back': ['Push back gently'],
         'Take ownership': ['Ownership'], 'Initiative': ['Proactivity'], 'Workaround': ['Work around'], 'Path forward': ['A couple of paths forward'],
         'For context': ['Context']}
PARTS = [('말 트기', '가볍게 답하고, 자연스럽게 말 꺼내기'), ('일정과 마감', '바쁘다고, 늦는다고, 미루자고 말하기'), ('회의', '끼어들고, 흐름을 잡고, 정리하기'),
         ('메일과 슬랙', '알리고, 챙기고, 부탁하기'), ('내 일로 만들기', '맡고, 넘기고, 끝까지 가기'), ('문제와 리스크', '막히고, 풀고, 미리 막기'),
         ('숫자와 근거', '어림잡고, 비교하고, 증명하기'), ('설득과 결정', '내 편을 만들고, 협상하고, 정하기'), ('사람과 피드백', '솔직하게, 그래도 따뜻하게'),
         ('성과와 커리어', '알리고, 인정받고, 잘 떠나기')]


def load_theme(cohorts):
    """plan.txt(배정) + quiz1~4.txt(퀴즈) + 최신 기수 설명을 합친다."""
    n56 = dict(l.rstrip('\n').split('^') for l in open(os.path.join(D, 'nuance56.txt'), encoding='utf-8'))
    fix = json.load(open(os.path.join(D, 'theme_fix.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'theme_fix.json')) else {}
    pool, seen = {}, {}
    for n in sorted(cohorts):
        for w in cohorts[n]:
            for dy in w['days']:
                for x in dy['words']:
                    k = x['en'] if x['en'].startswith('Push back (') else norm(x['en'])
                    pool[k] = x
                    pool['=' + x['en'].lower()] = x
                    seen.setdefault(k, set()).add(n)
    days, part = [], 0
    for l in open(os.path.join(D, 'plan.txt'), encoding='utf-8'):
        l = l.strip()
        if l.startswith('#'):
            part = int(re.match(r'#(\d+)', l)[1])
            continue
        ws = []
        for name in l.split('/'):
            k = name if name.startswith('Push back (') else norm(name)
            x = dict(pool.get('=' + name.lower()) or pool[k])
            x['en'] = name
            if name in n56 and x['_c'] <= 6:
                x['nuance'] = n56[name]
            x.update(fix.get(name, {}))
            c = set(seen[k])
            for m in MERGE.get(name, []):
                c |= seen[norm(m)]
            x['_n'] = len(c)
            ws.append(x)
        days.append({'part': part, 'words': ws})
    q = []
    for f in '1234':
        for l in open(os.path.join(D, f'quiz{f}.txt'), encoding='utf-8'):
            l = l.rstrip('\n')
            if l[0] == '#':
                continue
            if l[0] == '@':
                q.append({'title': l[1:], 'w': [], 's': []})
            elif l[0] == '?':
                a, t = l[1:].split('|')
                q[-1]['s'].append((int(a) - 1, t))
            else:
                en, kr, pr = l.split('|')
                m = re.match(r'(.*?)\[(.+?)\](.*)$', en)
                q[-1]['w'].append((m[1], m[2], m[3], kr, pr))
    assert len(q) == len(days)
    for d, z in zip(days, q):
        d.update(title=z['title'], qw=z['w'], qs=z['s'])
    return days


def theme_day(d, dn, color, mark, run, pno):
    words = d['words']
    L = [f'<div class="pg" style="--c:{color};--m:{mark}"><div class="tab" style="top:{70 + (d["part"] - 1) * 46}pt;height:46pt"></div><div class="in">'
         f'<div class="run"><span>YOUBUDDY BUSINESS ENGLISH</span><span>{E(run)}</span></div>'
         f'<div class="dh"><div><div class="dn">DAY<b>{dn:03d}</b></div><div class="dt">{E(d["title"])}</div></div></div>']
    for i, x in enumerate(words, 1):
        b = blank(x['ex_en'], re.sub(r'\(.*?\)', '', x['en']))
        exh = (E(b[0]) + '<mark>' + E(b[1]) + '</mark>' + E(b[2])) if b else E(x['ex_en'])
        rp = f'<span class="rp">유비챌에서 {x["_n"]}번</span>' if x['_n'] >= 2 else ''
        pr = f'<span class="pr">{E(x["pron"])}</span>' if x.get('pron') and len(x['en']) < 27 else ''
        lg = ' lg' if len(x['en']) > 20 else ''
        syn = ' · '.join(E(s) for s in x['syn'][:2])
        L.append(f'<div class="w"><div class="wh"><span class="no">{i}</span><span class="en{lg}">{E(x["en"])}</span>{pr}{rp}</div>'
                 f'<div class="df">{E(x["def"])}</div><div class="ex"><div class="e">{exh}</div><div class="k">{E(x["ex_kr"])}</div></div>'
                 f'<div class="lb">이럴 때 써요</div><div class="nu">{E(x["nuance"])}</div>'
                 + (f'<div class="sy"><b>비슷한 말</b> {syn}</div>' if syn else '') + '</div>')
    L.append(f'</div><div class="fo">{pno}</div></div>')
    k = dn % 3
    od = [0, 1, 2]
    od = od[k:] + od[:k]
    if dn % 2:
        od = od[::-1]
    R = [f'<div class="pg r" style="--c:{color};--m:{mark}"><div class="tab" style="top:{70 + (d["part"] - 1) * 46}pt;height:46pt"></div><div class="in">'
         f'<div class="run"><span>DAY {dn:03d} · {E(d["title"])}</span><span>혼자 퀴즈 · 내 문장</span></div>'
         '<div class="sec" style="margin-top:14pt"><span>혼자 퀴즈 A</span><i>왼쪽 장을 가리고, 빈칸에 오늘 표현을 써요</i></div>']
    ansA = []
    for j, i in enumerate(od, 1):
        a, m, z, kr, _ = d['qw'][i]
        ansA.append(m)
        w = min(150, max(70, 26 + len(m) * 5))
        R.append(f'<div class="q"><span class="n">{j}</span>{E(a)}<span class="bl" style="min-width:{w}pt"></span>{E(z)}<span class="k">{E(kr)}</span></div>')
    R.append('<div class="sec"><span>혼자 퀴즈 B</span><i>이 상황엔 어떤 표현이 맞을까요</i></div>')
    ansB, op = [], [1, 2, 0] if dn % 2 else [2, 0, 1]
    for j, (a, t) in enumerate(d['qs'], 4):
        ansB.append('ⓐⓑⓒ'[op.index(a)])
        ops = ''.join(f'<span>{"ⓐⓑⓒ"[n]} {E(words[i]["en"])}</span>' for n, i in enumerate(op))
        R.append(f'<div class="q b"><span class="n">{j}</span>{E(t)}<div class="ops">{ops}</div></div>')
    R.append('<div class="sec"><span>내 문장 만들기</span><i>내 업무의 사람·숫자·날짜를 넣어야 내 말이 돼요</i></div>')
    for x, qw in zip(words, d['qw']):
        R.append(f'<div class="my"><div class="p">{E(qw[4])}</div><div class="h">{E(x["en"])}</div><div class="ln"></div><div class="ln"></div></div>')
    R.append('<div class="chk"><span><i></i>소리 내서 3번 읽었어요</span><span><i></i>외웠어요</span><span><i></i>실제로 써먹었어요</span></div>')
    R.append(f'</div><div class="fo">{pno + 1}</div></div>')
    return ''.join(L) + ''.join(R), (ansA, ansB)


def build_theme(cohorts):
    days = load_theme(cohorts)
    nw = sum(len(d['words']) for d in days)
    body, toc, idx, ans = [], [], [], []
    pno, dn, cur = 4, 0, 0
    for d in days:
        p = d['part']
        color, mark = PAL[p - 1]
        name, sub = PARTS[p - 1]
        if p != cur:
            cur = p
            ds = [x for x in days if x['part'] == p]
            toc.append((p, name, sub, dn + 1, dn + len(ds), pno))
            body.append(f'<div class="pg part" style="--c:{color}"><div class="b">PART {p:02d}</div><h2>{E(name)}</h2><div class="wk">{E(sub)}</div>'
                        f'<div class="wk" style="position:absolute;bottom:44pt;margin:0;font-size:8.4pt">DAY {dn + 1:03d} - {dn + len(ds):03d} · 표현 {len(ds) * 3}개</div></div>')
            li = ''.join(f'<div><b>{dn + 1 + i:03d}</b><span>{E(x["title"])}<small>{E(" · ".join(w["en"] for w in x["words"]))}</small></span><i>{pno + 2 + i * 2}</i></div>' for i, x in enumerate(ds))
            body.append(f'<div class="pg r" style="--c:{color};--m:{mark}"><div class="in" style="--s:1"><div class="run"><span>PART {p:02d}</span><span>{E(name)}</span></div><div class="pl{" tight" if len(ds) > 19 else ""}">{li}</div></div><div class="fo">{pno + 1}</div></div>')
            pno += 2
        dn += 1
        h, a = theme_day(d, dn, color, mark, f'PART {p} · {name}', pno)
        body.append(h)
        ans.append((dn, a))
        idx += [(w['en'], pno) for w in d['words']]
        pno += 2
    # 여러 번 나온 표현
    top = sorted([(w['_n'], w['en'], w['def'], pg) for (d, pg) in zip(days, [None] * len(days)) for w in d['words'] if w['_n'] >= 3], key=lambda t: (-t[0], t[1].lower()))
    pmap = dict(idx)
    tr = ''.join(f'<div><b>{n}번</b><span>{E(en)}<small>{E(df)}</small></span><i>{pmap[en]}</i></div>' for n, en, df, _ in top)
    tail = [f'<div class="pg"><div class="in" style="--s:1"><div class="run"><span>START HERE</span><span>먼저 챙길 표현</span></div><h3 class="t">유비챌에서<br>세 번 이상 나온 표현</h3><div class="pl" style="margin-top:12pt">{tr}</div></div><div class="fo">{pno}</div></div>']
    toc.append((None, '먼저 챙길 표현', '세 번 이상 나온 표현 모음', 0, 0, pno)); pno += 1
    toc.append((None, '정답', '혼자 퀴즈 A · B', 0, 0, pno))
    per = 34
    for s in range(0, len(ans), per):
        li = ''.join(f'<div><b>{n:03d}</b><span>1 {E(a[0])} · 2 {E(a[1])} · 3 {E(a[2])} · 4 {b[0]} · 5 {b[1]}</span></div>' for n, (a, b) in ans[s:s + per])
        tail.append(f'<div class="pg{" r" if pno % 2 else ""}"><div class="in" style="--s:1"><div class="run"><span>ANSWERS</span><span>혼자 퀴즈 정답</span></div><div class="an">{li}</div></div><div class="fo">{pno}</div></div>')
        pno += 1
    toc.append((None, 'A to Z 찾아보기', '표현 색인', 0, 0, pno))
    tail.append(index_pages(idx, pno))
    ts = ''.join((f'<div><span>PART {p}  {E(a)}<small>{E(b)}</small></span><span>P.{pg}</span></div>' if p else f'<div><span>{E(a)}<small>{E(b)}</small></span><span>P.{pg}</span></div>') for p, a, b, d1, d2, pg in toc)
    tochtml = f'<div class="pg r"><div class="in" style="--s:1"><div class="run"><span>CONTENTS</span><span>목차</span></div><h3 class="t">지금 필요한 상황부터<br>펼쳐도 괜찮아요</h3><div class="toc" style="margin-top:16pt">{ts}</div></div><div class="fo">3</div></div>'
    fr = front('외국계 회사에서<br>바로 꺼내 쓰는<br><em>비즈니스 영어<br>표현집</em>', f'말 트기부터 연봉 이야기까지,<br>회사에서 진짜 쓰는 표현 {nw}개를 상황별로 모았어요.', 'BY YOUBUDDY', nw, len(days))
    fr = fr.replace('정답은 왼쪽 장에 그대로 있어요.', '정답은 책 맨 뒤에 모아뒀어요.').replace('"N번 나온 표현" 표시는 유비챌에서 여러 번 뽑힌 표현이에요.', '"유비챌에서 N번" 표시는 유버디 비즈니스 영어 챌린지에서 여러 번 뽑힌 표현이라는 뜻이에요.').replace('그만큼 자주 쓰인다는 뜻이니 먼저 챙기세요.', '먼저 챙기고 싶다면 이 표시부터 보세요.').replace('<div class="pg r"><div class="in"><div class="run"><span>HOW', '<div class="pg"><div class="in"><div class="run"><span>HOW')
    return fr + tochtml + ''.join(body) + ''.join(tail), nw, days


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'archive'
    cohorts = load()
    rep = repeat_counts(cohorts)
    if mode == 'archive':
        inner = build_archive(cohorts, rep)
        out = os.path.join(HERE, 'out_archive.html')
    else:
        inner, nw, _ = build_theme(cohorts)
        out = os.path.join(HERE, 'out_theme.html')
        print('theme words', nw)
    doc = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{css()}</style></head><body>{inner}{FIT_JS}</body></html>'
    assert '\u2014' not in doc and '\u2013' not in doc
    open(out, 'w', encoding='utf-8').write(doc)
    nb = miss = 0
    for w in sum(cohorts.values(), []):
        for dy in w['days']:
            for x in dy['words']:
                nb += 1
                miss += blank(x['ex_en'], x['en']) is None
    print('cohorts', sorted(cohorts), 'words', nb, 'blank 실패', miss, 'repeat', sum(1 for v in rep.values() if len(v) >= 2))


if __name__ == '__main__':
    main()
