#!/usr/bin/env python3
"""유비챌 표현집 생성기.
  python3 build_book.py archive   기수 순서 (아카이빙용)
  python3 build_book.py theme     상황별 (판매용, data/theme_map.json 필요)
데이터: data/app{N}.json (5~11기 앱 추출), data/early{N}.json (1~4기, 같은 형식)
"""
import json, re, sys, os, html, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
PH = {'someone', "someone's", "one's", 'something', 'your', "you", "somebody"}
COHORT_META = {1: '2025.12', 2: '2026.01', 3: '2026.02', 4: '2026.03', 5: '2026.04', 6: '2026.06', 7: '2026.07',
               8: '2026.08', 9: '2026.09', 10: '2026.10', 11: '2026.11'}


def clean(s):
    if not isinstance(s, str):
        return s
    return s.replace('\u2014', ', ').replace('\u2013', '-').replace(' ,', ',').strip()


def norm(en):
    s = re.sub(r'\(.*?\)', '', en.lower())
    s = re.sub(r"[^a-z' ]", ' ', s)
    s = re.sub(r'\b(circling)\b', 'circle', s)
    toks = [t for t in s.split() if t not in ('a', 'an', 'the', 'it', 'for', 'now')]
    toks = [re.sub(r"(ies)$", 'y', t) for t in toks]
    toks = [t[:-1] if len(t) > 4 and t.endswith('s') and not t.endswith("'s") and not t.endswith('ss') else t for t in toks]
    return ' '.join(toks)


def load():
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
    return cohorts


def repeat_counts(cohorts):
    seen = {}
    for n, weeks in cohorts.items():
        for w in weeks:
            for dy in w['days']:
                for x in dy['words']:
                    seen.setdefault(norm(x['en']), set()).add(n)
    extra = os.path.join(D, 'early_mains.json')  # {"1": [...], ...} 1~4기 메인 목록만 (본문 데이터 전)
    if os.path.exists(extra):
        for n, lst in json.load(open(extra, encoding='utf-8')).items():
            for en in lst:
                seen.setdefault(norm(en), set()).add(int(n))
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
ANY = r"[\w'’]+(?:\s[\w'’]+){0,2}"


def blank(ex, en):
    """예문에서 표현 자리를 빈칸으로. 못 찾으면 None."""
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
body{font-family:"Noto Sans CJK KR",sans-serif;color:#232323;font-size:8.6pt;line-height:1.55}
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
.cover h1{font-size:44pt;line-height:1.15;font-weight:900;letter-spacing:-1.5pt;margin-top:120pt}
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
.ix div{display:flex;justify-content:space-between;break-inside:avoid}.ix span{color:#999;margin-left:4pt}
.ix h4{font-size:9pt;font-weight:900;color:#F3589B;margin-top:5pt;break-after:avoid}
'''


FIT_JS = '''<script>
for(const el of document.querySelectorAll('.in')){if(el.style.getPropertyValue('--s'))continue;let s=1.24;el.style.setProperty('--s',s);while(el.scrollHeight>el.clientHeight+1&&s>0.74){s-=0.02;el.style.setProperty('--s',s)}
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
    order = order[k:] + order[:k]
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
    out, per = [], 108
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
        wk = ''.join(f'<div><span>WEEK {i}</span>{E(w.get("subtitle") or w.get("title") or "")}</div>' for i, w in enumerate(weeks, 1))
        body.append(f'<div class="pg part" style="--c:{color}"><div class="b">YOUBUDDY CHALLENGE · {COHORT_META.get(n,"")}</div><h2>{n}기</h2><div class="wk">{wk}</div></div>')
        pno += 1
        body.append(f'<div class="pg" style="background:#232323"></div>') if pno % 2 == 1 else None
        if pno % 2 == 1:
            pno += 1
        for wi, w in enumerate(weeks, 1):
            for dy in w['days']:
                daynum += 1
                run = f'{n}기 · WEEK {wi} · {w.get("subtitle") or w.get("title") or ""}'
                body.append(day_pages(dy, daynum, run, color, mark, rep, pno))
                for x in dy['words']:
                    idx.append((x['en'], pno))
                pno += 2
    tocs = ''.join(f'<div><span>{a}<small>{b}</small></span><span>P.{p}</span></div>' for a, b, p in toc) + f'<div><span>A to Z 찾아보기</span><span>P.{pno}</span></div>'
    tochtml = f'<div class="pg"><div class="in"><div class="run"><span>CONTENTS</span><span>목차</span></div><h3 class="t">기수 순서로 보기</h3><div class="toc" style="margin-top:16pt">{tocs}</div></div><div class="fo">3</div></div>'
    lo, hi = min(cohorts), max(cohorts)
    fr = front('유비챌<br><em>표현 아카이브</em>', f'유비챌 {lo}기부터 {hi}기까지,<br>매일 세 개씩 쌓아 온 표현을 순서대로 모았어요.', f'ARCHIVE · {lo}~{hi}기', nwords, ndays)
    return fr + tochtml + ''.join(b for b in body if b) + index_pages(idx, pno)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'archive'
    cohorts = load()
    rep = repeat_counts(cohorts)
    if mode == 'archive':
        inner = build_archive(cohorts, rep)
        out = os.path.join(HERE, 'out_archive.html')
    else:
        raise SystemExit('theme 판은 data/theme_map.json 이 준비된 뒤 만듭니다')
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
