// 12기 유버디 톡 이미지 생성기 (2026-12-26). 실제 캡처가 아니라 앱과 같은 톤의 목업.
// 실행: NODE_PATH=/opt/npm-tools/node_modules node _archive/12기/운영/make_tip_images.js   → 12th/assets/tips/*.png
// 다음 기수: COHORT, 단어 예시만 바꿔서 다시 돌린다.
const { chromium } = require('playwright'); const path = require('path');
const COHORT = '12기', URL = 'youbuddy.co.kr/12th', OUT = path.join(process.cwd(), '12th/assets/tips');
const B = '#2E8ED8', BD = '#1B659F', BS = '#CDE5F7', BG = '#EAF4FC';
const hl = (h, st = '') => `<div class="hl" style="${st}">${h}<span class="here">👆 여기</span></div>`;
const btn = (t, k = 'p') => `<div class="btn ${k}">${t}</div>`;
const row = (a, b = '') => `<div class="row"><b>${a}</b>${b ? `<span>${b}</span>` : ''}</div>`;
const word = (en, pr, df, ex, kr = '') => `<div class="word"><div class="en">${en}</div><div class="pr">${pr}</div><div class="df">${df} <i>🔊</i></div><div class="ex">${ex} <i>🔊</i>${kr ? `<small>${kr}</small>` : ''}</div></div>`;
const hero = (n, label) => `<div class="hero"><small>my progress · day ${n}/20</small><div class="big"><em>${n - 1}</em>/20</div>${label}</div>`;
const tabs = (on) => `<div class="tabs">${['홈', '내 학습', '커뮤니티', '프리미엄', '나'].map((t) => `<span class="${t === on ? 'on' : ''}">${t}</span>`).join('')}</div>`;
const box = (h) => `<div class="in">${h}</div>`;
const T = {
  d0_howto_1: ['하루 인증, 어디를 누르면 되나요? (1/3)', [
    ['홈에서 [오늘 학습하러 가기] 누르기', hero(1, hl(btn('오늘 학습하러 가기 →')))],
    ['표현 3개 소리 내어 읽고<br>[3번씩 소리 내어 읽었어요] 누르기', word('Heads-up', '/ˈhedz ʌp/', '미리 알려주는 귀띔', 'Just a heads-up, the approval might take two more weeks.') + hl(btn('✓ 3번씩 소리 내어 읽었어요', 'g'))]]],
  d0_howto_2: ['하루 인증, 어디를 누르면 되나요? (2/3)', [
    ['한국어 한 문장 → 영어 한 문장 쓰고<br>[제출하기] (문장 3개 전부)', box(`<div class="ta">미리 말씀드리면, 다음 주 수요일쯤 끝날 것 같아요.</div><div class="ta">Just a heads-up, it should be done by next Wednesday.</div>`) + hl(btn('제출하기'), 'width:46%;margin-left:auto')],
    ['페이지 맨 아래<br>[인증 마무리로 가기] 누르기', box(row('문장 3개 제출 완료', '✓')) + hl(btn('인증 마무리로 가기 →'))]]],
  d0_howto_3: ['하루 인증, 어디를 누르면 되나요? (3/3)', [
    ['단어 시험 70% 넘으면 자동 완료 →<br>[인증 완료하기 ✓] 누르기', box(row('오늘의 표현 3번씩 소리 내어 읽기', '완료') + row('내 문장 3개 제출하기', '완료') + row('단어 시험 바로 풀기', '완료')) + hl(btn('인증 완료하기 ✓'))],
    ['[알겠어요, 녹음할게요] 누르고<br>문장 3개 앱에서 바로 녹음하기', `<div class="dark"><b>오늘 쓴 문장 3개, 소리 내어 읽어볼까요?</b><p>1. Just a heads-up, the approval might take two more weeks.</p><p>2. I'll keep you posted as soon as we hear back.</p><p>3. As of now, we're still on track for March.</p>${hl(btn('알겠어요, 녹음할게요', 'w'))}</div>`]]],
  d1_tip: ['오늘의 앱 팁 1 · 앱처럼 깔아두기 + 듣기', [
    ['아이폰: 사파리 → 공유 버튼 →<br>[홈 화면에 추가]', box(row('복사') + row('즐겨찾기에 추가') + hl(row('홈 화면에 추가', '＋'))) ],
    ['갤럭시: 크롬 → 메뉴(⋮) →<br>[홈 화면에 추가]', box(row('새 탭') + row('북마크') + hl(row('홈 화면에 추가', '＋')))],
    ['단어·예문 옆 🔊 눌러 듣고<br>바로 따라 중얼거리기', word('Heads-up', '/ˈhedz ʌp/', '미리 알려주는 귀띔', 'Just a heads-up, the approval might take two more weeks.').replace('<i>🔊</i>', '<i class="on">🔊</i>')]]],
  d2_tip: ['오늘의 앱 팁 2 · 단어 아래 비슷한 말', [
    ['오늘 표현 카드를<br>아래로 조금만 내려보기', word('Slip', '/slɪp/', '(일정이) 밀리다', 'The launch date slipped by two weeks.')],
    ['같은 상황, 톤만 다른 표현이<br>2개씩 적혀 있어요', box(`<div class="k">비슷한 말</div>` + hl(`<div class="chips"><span>Fall behind</span><span>Get delayed</span></div>`) + `<p class="note">"일정이 밀렸어요"를 세 가지로!</p>`)]]],
  d3_tip: ['오늘의 앱 팁 3 · AI 첨삭은 한국어로 먼저', [
    ['영어부터 쓰지 말고<br>한국어로 하고 싶은 말 먼저', box(hl(`<div class="ta">승인까지 석 달쯤 걸린다고 미리 말해두고 싶어요.</div>`) + `<div class="ta dim">The lead time for approval is about three months.</div>`)],
    ['[나] 탭 오른쪽 위 ⚙️ 설정 →<br>직무 적어두기', box(`<div class="k">내 정보 관리</div>` + row('이름', '유버디') + hl(row('직무', '예: 마케팅, 구매, RA')) ) + tabs('나')]]],
  d4_tip: ['오늘의 앱 팁 4 · 효율 제일 좋은 순서', [
    ['🔊 듣고 따라 말하고<br>영어 예문만 보고 뜻 떠올리기', word('Buffer', '/ˈbʌfər/', '일정·재고의 여유분', "Let's build in a two-week buffer.") + hl(btn('한국어 뜻 보기', 'g'), 'width:60%')],
    ['한국어 보고 영어로 만들기<br>(AI 첨삭까지)', box(`<div class="ta">혹시 모르니 2주 여유를 두죠.</div><div class="ta dim">영어로 한 문장 써보세요</div>`) + hl(btn('AI 첨삭'), 'width:46%;margin-left:auto')],
    ['인증 → 녹음 제출<br>바쁜 날은 1번 표현만!', box(row('인증 완료하기', '✓') + row('녹음 제출', '🎙'))]]],
  d5_tip: ['오늘의 앱 팁 5 · 첫 주간 테스트', [
    ['Day 5 인증하면 홈에<br>[주간 테스트 보러가기]가 생겨요', hl(`<div class="banner"><b>Week 1 단어.. 진짜 다 외워졌을까요?</b><span>주간 테스트 보러가기 →</span></div>`)],
    ['한국어 보고 영어 떠올린 뒤 탭!<br>막힌 건 [기억 안나요] 체크', box(row('미리 말씀드리면, 승인이 2주 더 걸릴 수도 있어요.') + `<div class="ta dim">탭해서 영어 확인하기</div>` + hl(btn('기억 안나요', 'g'), 'width:50%'))]]],
  d6_tip: ['오늘의 앱 팁 6 · 내 약점 복습이 열렸어요', [
    ['2주차부터 홈에<br>[내 약점 복습] 버튼이 생겨요', hero(6, btn('오늘 학습하러 가기 →') + hl(btn('✍️ 내 약점 복습 →', 'd')))],
    ['내가 제일 자주 흔들린 표현<br>TOP 3부터 확인', box(`<div class="k">내 약점 TOP 3</div>` + hl(row('1 · Turnaround time', '받아서 돌려주기까지 걸리는 시간') + row('2 · Factor in', '계획에 미리 넣어 계산하다') + row('3 · Pending', '아직 결정·처리를 기다리는')))]]],
  d7_tip: ['오늘의 앱 팁 7 · 녹음은 한 번에 제출', [
    ['문장 3개 한 번에 읽고<br>다시 찍지 말고 바로 [제출]', `<div class="dark"><b>🎙 녹음 중 · 00:18</b><p>1. I'm following up on the documents I requested last week.</p><p>2. I'll chase up the supplier today.</p>${hl(btn('제출하기', 'w'))}</div>`],
    ['[나] 탭에서 내 녹음<br>언제든 다시 듣기', box(`<div class="k">🎙 내 녹음</div>` + row('Day 1', '▶ 듣기') + row('Day 2', '▶ 듣기') + hl(row('Day 6', '▶ 듣기'))) + tabs('나')]]],
  d8_tip: ['오늘의 앱 팁 8 · 인증 보드 보는 법', [
    ['자정 전 인증 = 정시 (파란 칸)<br>자정 지나 채우면 = 지각 (갈색 칸)', box(`<div class="k">Daily Streak Board</div><div class="lg"><i style="background:${B}"></i>정시 <i style="background:#B79A6B"></i>지각</div><div class="grid">${[1, 1, 1, 2, 1, 1, 0, 0, 0, 0].map((v) => `<i style="background:${v === 1 ? B : v === 2 ? '#B79A6B' : '#EFE8DC'}"></i>`).join('')}</div>`)],
    ['완주 선물 기준은<br>정시 18일 + 파이널 응시', box(hl(row('정시 인증', '18일 이상')) + row('파이널 테스트', '응시') + `<p class="note">20일 중 18일이니까 이틀은 쉬어가도 OK</p>`)]]],
  d9_tip: ['오늘의 앱 팁 9 · 단어시험 잘 보는 법', [
    ['어제 표현 3개 팝업,<br>넘기지 말고 🔊 한 번씩 듣기', box(`<div class="k">어제 표현 빠르게 한 번</div>` + row('Verify', '사실이 맞는지 확인하다') + row('Validate', '기준에 맞는지 검증하다') + hl(btn('🔊 한 번씩 듣고 가기', 'g')))],
    ['오늘 예문에<br>지난 단어도 같이 넣어보기', box(hl(`<div class="ta">Just a heads-up, there's a <b>discrepancy</b> in section 3.</div>`) + `<p class="note">예전 표현을 쓰면 AI가 칭찬해줘요 👏</p>`)],
    ['시험 시작 전 화면에서<br>문항 수 고르기', box(hl(`<div class="chips"><span>5문항</span><span class="on">10문항</span></div>`) + `<p class="note">머리 아픈 날은 5문항만!</p>`)]]],
  d10_tip: ['오늘의 앱 팁 10 · 잠금화면 단어장', [
    ['[내 학습] 탭 Week 1에서<br>[잠금화면 단어장 받기]', tabs('내 학습') + box(`<div class="k">WEEK 1 · 일정이 움직일 때</div>` + hl(btn('📱 잠금화면 단어장 받기', 'g')))],
    ['지난주 15개 표현이<br>잠금화면 이미지로!', `<div class="lock">${['Heads-up', 'Keep someone posted', 'As of now', 'Slip', 'Push out'].map((w) => `<span>${w}</span>`).join('')}<small>+ 10개</small></div>`]]],
  d11_tip: ['오늘의 앱 팁 11 · 홈 랜덤 복습 3개', [
    ['홈에 들어오면 뜨는<br>랜덤 복습 3개, 하루 한 번만!', box(`<div class="k">🎲 랜덤 복습 3개</div>` + hl(row('Lead time', '?') + row('Nudge', '?') + row('Outstanding', '?')))],
    ['바쁜 날은<br>[오늘은 그만 보기] 눌러도 돼요', box(btn('풀어보기') + hl(btn('오늘은 그만 보기', 'g')))]]],
  d12_tip: ['오늘의 앱 팁 12 · 오늘 표현 카드', [
    ['인증 마치고 뜨는<br>[오늘 인증 카드] 열기', box(row('Day 12 인증 완료', '🎉') + hl(btn('📸 오늘 인증 카드')))],
    ['표현 하나 골라 카드로!<br>스토리·카톡으로 보내기', `<div class="share"><small>YOUBUDDY · DAY 12</small><b>Non-negotiable</b><span>협의 대상이 아닌</span></div>` + hl(btn('이미지 저장 · 공유', 'g'))]]],
  d13_tip: ['오늘의 앱 팁 13 · 커뮤니티 탭', [
    ['[커뮤니티] 탭에서<br>다른 분들 문장 훑어보기', hl(tabs('커뮤니티'), 'padding:6px') + box(row('Given that it\'s year-end, replies may be slow.') + row('In light of the audit, we revised the plan.'))],
    ['마음에 드는 문장은<br>북마크해두기', box(hl(row('Let me explain the rationale.', '🔖')) + `<p class="note">같은 표현인데 직무마다 문장이 달라요</p>`)]]],
  d14_tip: ['오늘의 앱 팁 14 · 첨삭 피드백 👍👎', [
    ['AI 첨삭 결과 바로 아래<br>👍 👎 버튼', box(`<div class="k">AI 첨삭</div><div class="ta">What are the implications for the launch timeline?</div>` + hl(`<div class="chips"><span>👍 좋아요</span><span>👎 아쉬워요</span></div>`))],
    ['"이건 좀 아닌데" 싶으면<br>👎 누르고 한 줄 남기기', box(hl(`<div class="ta">제 업종에서는 이 표현을 잘 안 써요</div>`) + `<p class="note">매일 밤 읽고 다음 첨삭에 반영해요 🧡</p>`)]]],
  d15_tip: ['오늘의 앱 팁 15 · 나의 다짐 다시 보기', [
    ['[나] 탭 맨 위,<br>처음 정한 인증 시각 확인', tabs('나') + box(`<div class="k">MY PLEDGE</div>` + hl(row('매일 인증 시각', '오전 8:30')))],
    ['3주 해보니 안 맞았다면<br>지금 바꾸기', box(hl(btn('+ 다짐 고치기', 'g')) + `<p class="note">마지막 주는 진짜 되는 시간으로~</p>`)]]],
  d16_tip: ['오늘의 앱 팁 16 · 내 대본 모아 보기', [
    ['[나] 탭 [내 대본]에<br>3주치 문장이 다 모여 있어요', tabs('나') + hl(`<div class="banner"><b>내 대본 모음</b><span>지금까지 45개 문장 →</span></div>`)],
    ['영어 회의 전에<br>한 번 쭉 소리 내어 읽기', box(row('Just a heads-up, the approval might take two more weeks.') + row('Could you send the supporting documents by Friday?') + row('I\'d love to help, but my hands are tied.'))]]],
};
const CSS = `*{box-sizing:border-box;margin:0;padding:0}body{font-family:'Noto Sans CJK KR','Noto Sans KR',sans-serif;background:#fff;color:#2A1F14}
.card{width:1080px;background:#FBF6EE;padding:52px 48px 56px}h1{font-size:44px;font-weight:900;letter-spacing:-0.03em;line-height:1.25}.sub{margin-top:8px;font-size:22px;color:#9A8B73}
.steps{margin-top:34px;display:grid;grid-template-columns:1fr 1fr;gap:34px 30px;align-items:start}.step h3{display:flex;gap:14px;align-items:flex-start;font-size:25px;font-weight:800;line-height:1.4;min-height:74px}
.num{flex:none;width:46px;height:46px;border-radius:50%;background:#E85D8F;color:#fff;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:900}
.panel{margin-top:16px;background:#fff;border:2px solid #E7DDC8;border-radius:14px;padding:22px;display:flex;flex-direction:column;gap:14px}
.in{background:#FBF7F0;border:1.5px solid #EDE4D3;border-radius:10px;padding:16px;display:flex;flex-direction:column;gap:10px}
.hl{position:relative;border:5px solid #D94A5C;border-radius:14px;padding:8px;margin-bottom:26px}.here{position:absolute;left:50%;bottom:-36px;transform:translateX(-50%);font-size:21px;font-weight:800;color:#D94A5C;white-space:nowrap}
.btn{border-radius:999px;padding:18px 14px;text-align:center;font-size:24px;font-weight:800}.btn.p{background:${B};color:#fff}.btn.g{background:#fff;border:2px solid #D8CDB8;color:#2A1F14}.btn.d{background:#3A2E22;color:#fff;margin-top:10px}.btn.w{background:#fff;color:#2A1F14}
.row{display:flex;justify-content:space-between;gap:12px;align-items:center;background:#fff;border:1.5px solid #EDE4D3;border-radius:10px;padding:14px 16px;font-size:21px;line-height:1.4}.row b{font-weight:700}.row span{flex:none;color:#9A8B73;font-size:18px;max-width:55%;text-align:right}
.word{background:#FBF7F0;border:1.5px solid #EDE4D3;border-radius:10px;padding:20px}.word .en{font-size:38px;font-weight:900;color:${BD};letter-spacing:-0.02em}.word .pr{font-size:18px;color:#9A8B73;margin-top:2px}.word .df{margin-top:10px;font-size:21px;font-weight:700}.word .ex{margin-top:12px;background:#fff;border-radius:10px;padding:14px;font-size:21px;line-height:1.45}.word small{display:block;margin-top:6px;color:#9A8B73;font-size:18px}
.word i{font-style:normal;display:inline-block;margin-left:6px;padding:2px 8px;border-radius:999px;border:1.5px solid #D8CDB8;font-size:17px}.word i.on{border:4px solid #D94A5C}
.hero{background:#2A1F14;border-radius:18px;padding:24px;color:#fff;display:flex;flex-direction:column;gap:12px}.hero small{font-size:16px;color:#B9AC97;font-family:monospace}.hero .big{font-size:72px;font-weight:900;color:#6E6255;line-height:1}.hero .big em{font-style:normal;color:${B}}.hero .hl{margin-bottom:30px}.hero .here{color:#FF9AA8}
.tabs{display:flex;justify-content:space-between;background:#2A1F14;border-radius:999px;padding:8px 12px}.tabs span{color:#D9CFBE;font-size:19px;padding:8px 14px;border-radius:999px;font-weight:700}.tabs span.on{background:#fff;color:#2A1F14}
.ta{background:#fff;border:1.5px solid #D8CDB8;border-radius:10px;padding:16px;font-size:21px;line-height:1.5}.ta.dim{color:#B9AC97}.ta b{color:${BD}}
.dark{background:#1D3A52;border-radius:14px;padding:22px;color:#fff;display:flex;flex-direction:column;gap:10px}.dark b{font-size:24px;line-height:1.4}.dark p{background:rgba(255,255,255,0.1);border-radius:10px;padding:12px 14px;font-size:19px;line-height:1.45}.dark .hl{margin-top:8px}.dark .here{color:#FFB3BD}
.k{font-size:17px;font-weight:800;color:#9A8B73;letter-spacing:0.06em}.chips{display:flex;gap:10px;flex-wrap:wrap}.chips span{background:${BG};border:1.5px solid ${BS};color:${BD};border-radius:999px;padding:10px 18px;font-size:21px;font-weight:800}.chips span.on{background:${B};color:#fff;border-color:${B}}
.note{font-size:19px;color:#7A6C58;line-height:1.5}.banner{background:${BG};border:2px solid ${BS};border-radius:12px;padding:20px;display:flex;flex-direction:column;gap:8px}.banner b{font-size:25px}.banner span{color:${BD};font-size:21px;font-weight:800}
.lg{display:flex;gap:14px;align-items:center;font-size:19px;color:#7A6C58}.lg i,.grid i{display:inline-block;width:34px;height:34px;border-radius:7px}.lg i{width:22px;height:22px;margin-right:-6px}.grid{display:flex;gap:8px;flex-wrap:wrap}
.lock{background:#2A1F14;border-radius:22px;padding:34px 24px;display:flex;flex-direction:column;gap:14px;align-items:center}.lock span{color:#fff;font-size:26px;font-weight:800}.lock small{color:#B9AC97;font-size:19px}
.share{background:${BD};border-radius:14px;padding:34px 24px;color:#fff;display:flex;flex-direction:column;gap:10px;align-items:center}.share small{font-size:16px;letter-spacing:0.1em;opacity:.8}.share b{font-size:40px;font-weight:900}.share span{font-size:22px}
.rw{background:#fff;border:2px solid #E7DDC8;border-radius:16px;padding:30px;margin-top:30px}.rw .tag{display:inline-block;background:${B};color:#fff;border-radius:999px;padding:8px 18px;font-size:20px;font-weight:800}.rw h2{margin-top:16px;font-size:36px;font-weight:900}.rw .c{margin-top:6px;font-size:21px;color:#9A8B73}.rw li{list-style:none;margin-top:18px;font-size:27px;font-weight:800;display:flex;gap:12px;align-items:center}.rw li:before{content:'';width:16px;height:16px;border-radius:50%;background:${B};flex:none}
.foot{margin-top:28px;font-size:21px;color:#7A6C58;line-height:1.8}`;
const page = (title, steps) => `<div class="card"><h1>${title}</h1><div class="sub">유버디 ${COHORT} · ${URL}</div><div class="steps">${steps.map(([c, h], i) => `<div class="step"><h3><span class="num">${i + 1}</span><span>${c}</span></h3><div class="panel">${h}</div></div>`).join('')}</div></div>`;
const reward = `<div class="card"><div class="sub" style="margin:0">유버디 ${COHORT}</div><h1 style="margin-top:10px">완주 선물, 이렇게 받아요</h1><div class="sub">조건은 딱 두 개: 정시 인증 18일 + 파이널 테스트 응시</div>
<div class="rw"><span class="tag">정시 18일 이상</span><h2>정시로 18일 + 파이널 응시</h2><div class="c">그날 자정 전 인증 18일 이상</div><ul><li>${COHORT} 4주 단어집 PDF</li><li>나만의 약점 복습 노트 PDF</li></ul></div>
<div class="foot">· 정시 = 그날 자정 전까지 인증. 20일 중 18일이라 이틀은 쉬어가도 돼요<br>· 파이널은 점수로 거르지 않아요. 응시만 하면 OK<br>· 약점 복습 노트 = 내가 흔들린 표현만 모은, 사람마다 다른 노트</div></div>`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1200 }, deviceScaleFactor: 2 });
  const all = Object.entries(T).map(([k, [t, s]]) => [k, page(t, s)]).concat([['reward', reward]]);
  for (const [k, h] of all) { await p.setContent(`<style>${CSS}</style>${h}`); await p.waitForTimeout(150); await (await p.$('.card')).screenshot({ path: path.join(OUT, k + '.png') }); }
  console.log('made', all.length); await b.close();
})();
