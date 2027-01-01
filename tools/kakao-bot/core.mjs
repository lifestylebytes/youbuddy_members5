// 유비챌 출석봇 · 계산과 문구 (네트워크 없음, test.mjs 로 검증)
// 기준은 앱의 vsCopyBuckets (12th/index.html) 와 같다: 쉬는 분(4일 연속 미인증)은 부르지 않고, 시차 대기 중인 분도 뺀다.
import vm from 'node:vm';

export const TOTAL_DAYS = 20;
export const MAX_MENTIONS = 15;   // 카카오: 한 응답에 멘션 15명까지
export const MAX_TEXT = 480;      // 500자를 넘으면 카톡에서 접힌다
const REST_DAYS = 4;
const TZ_WAIT_MIN = -120;

export function kst(now = new Date()) {
  const d = new Date(now.getTime() + 9 * 3600e3);
  return { ymd: d.toISOString().slice(0, 10), minutes: d.getUTCHours() * 60 + d.getUTCMinutes(), dow: d.getUTCDay() };
}
export function dayDate(start, n) {
  const d = new Date(start + 'T00:00:00Z');
  for (let left = n - 1; left > 0;) {
    d.setUTCDate(d.getUTCDate() + 1);
    if (d.getUTCDay() % 6) left -= 1;
  }
  return d.toISOString().slice(0, 10);
}
// 그 날짜가 Day 몇인지. 주말, 시작 전, 종료 후는 0.
export function dayOn(start, ymd) {
  for (let n = 1; n <= TOTAL_DAYS; n += 1) if (dayDate(start, n) === ymd) return n;
  return 0;
}
export function tzShiftMinutes(text) {
  const m = String(text || '').match(/([+-]?)\s*(\d+)(?::(\d+)|\.(\d+))?\s*h?/i);
  if (!m) return 0;
  const min = Number(m[2]) * 60 + (m[3] ? Number(m[3]) : m[4] ? Math.round(Number('0.' + m[4]) * 60) : 0);
  return m[1] === '-' ? -min : min;
}
function stillThatDay(row, day, start, now) {
  const shift = tzShiftMinutes(row.timezone_text);
  if (shift > TZ_WAIT_MIN) return false;
  return kst(new Date(now.getTime() + shift * 60e3)).ymd <= dayDate(start, day);
}
export function isResting(verified, day) {
  if (verified.has(day)) return false;
  let run = 0;
  for (let d = day - 1; d >= 1 && !verified.has(d); d -= 1) run += 1;
  return run >= REST_DAYS;
}
export function people(rows, exclude = []) {
  const skip = new Set(exclude.map(norm));
  return rows.filter((r) => r.member_key && !r.member_key.startsWith('__')
    && ![r.member_key, r.member_name, r.english_name].some((x) => x && skip.has(norm(x))));
}
// checks = null 이면 녹음은 따지지 않는다 (서버에서 못 읽었을 때 잘못 부르지 않게)
export function buckets(rows, checks, day, start, now) {
  const out = { both: [], recOnly: [], webOnly: [], done: [], waiting: [], resting: [] };
  for (const r of rows) {
    const v = new Set((r.verified_days || []).map(Number));
    const dayChecks = (checks && checks['d' + day]) || {};
    const web = v.has(day);
    const rec = !checks || !!(dayChecks[r.member_key] || dayChecks[r.member_name]);
    if (web && rec) out.done.push(r);
    else if (isResting(v, day)) out.resting.push(r);
    else if (stillThatDay(r, day, start, now)) out.waiting.push(r);
    else if (web) out.recOnly.push(r);
    else if (rec && checks) out.webOnly.push(r);
    else out.both.push(r);
  }
  return out;
}

export const norm = (s) => String(s || '').normalize('NFC').toLowerCase().replace(/[\s@·_.-]/g, '');
export function findMember(rows, typed) {
  const q = norm(typed);
  if (!q) return { error: 'empty' };
  const hit = rows.filter((r) => [r.english_name, r.member_name].some((x) => x && norm(x) === q));
  if (hit.length === 1) return { member: hit[0] };
  return { error: hit.length ? 'many' : 'none' };
}
// 봇 이름은 무엇이든 상관없게, 앞에 붙은 @이름 은 통째로 무시한다.
export function parseCommand(content) {
  const m = String(content || '').trim().match(/^(?:@.*?\s)?(연결|도움말)(?:\s+(.+))?$/);
  return m ? { name: m[1], arg: (m[2] || '').trim() } : null;
}

export const help = (bot) => '안녕하세요, ' + bot + '입니다 :)\n\n처음 한 번만 이렇게 보내주세요!\n@' + bot + ' 연결 앱닉네임\n(예: 연결 Buddy)\n\n그럼 밤 10시에 아직 인증 전일 때 살짝 불러드릴게요.\n궁금한 건 유버디 1:1 챗으로 남겨주세요 🧡';

const simple = (text, mentions) => ({
  version: '2.0',
  template: { outputs: [{ simpleText: { text } }] },
  ...(mentions && Object.keys(mentions).length ? { extra: { mentions } } : {}),
});
export const textResponse = (text) => simple(text);

// 분류 이름은 앱 "인증 상태 복사" 와 똑같이 쓴다.
const GROUPS = [['❌ 웹 미인증 + 녹음 미인증', 'both'], ['🎤 녹음 미인증', 'recOnly'], ['❓ 웹 미인증', 'webOnly']];
const label = (r) => r.label || r.english_name || r.member_name;

// links: { member_key: botUserKey }. 연결 안 한 분은 이름만 적는다 (멘션 알림 없음).
function nameList(b, links, intro, outro) {
  const out = [];
  let text = intro, mentions = {}, count = 0;
  const flush = () => { out.push(simple(text, mentions)); text = ''; mentions = {}; count = 0; };
  for (const [title, kind] of GROUPS) {
    let head = true;
    for (const r of b[kind]) {
      const id = links[r.member_key];
      const key = 'u' + count;
      const piece = id ? '{{#mentions.' + key + '}}' : label(r);
      const lead = head ? (text ? '\n\n' : '') + title + '\n' : ' ';
      if ((id && count >= MAX_MENTIONS) || (text + lead + piece).length > MAX_TEXT) {
        flush();
        text = title + '\n' + (id ? '{{#mentions.u0}}' : label(r));
        if (id) { mentions.u0 = { type: 'botUserKey', id }; count = 1; }
      } else {
        text += lead + piece;
        if (id) { mentions[key] = { type: 'botUserKey', id }; count += 1; }
      }
      head = false;
    }
  }
  if ((text + '\n\n' + outro).length > MAX_TEXT) flush();
  text = text ? text + '\n\n' + outro : outro;
  flush();
  return out;
}
export function reminder(b, day, links) {
  if (!GROUPS.some(([, k]) => b[k].length)) return [simple('Day ' + day + ', 오늘 분량 다들 끝내셨어요! 👏\n편하게 쉬세요 🧡')];
  return nameList(b, links, 'Day ' + day + ' 리마인드예요 :)\n자정까지 2시간 남았어요!',
    '오늘 못 하셔도 괜찮아요. 나중에 채우면 1일로 인정돼요 (지각으로 표시) 🧡');
}
// 앱 "전날 인증률 공지" 와 같은 계산: 분자 = 웹 인증한 분, 분모 = 쉬는 분 제외
export function rate(b) {
  const total = b.both.length + b.recOnly.length + b.webOnly.length + b.waiting.length + b.done.length;
  const web = b.done.length + b.recOnly.length;
  return { total, web, pct: total ? Math.round(web / total * 1000) / 10 : 0 };
}
export function yesterday(b, day, links, { start, cohort, cheer }) {
  const r = rate(b);
  const intro = '🌅 어제 (' + dayDate(start, day) + ', Day ' + day + ') ' + cohort + ' 인증률: ' + r.pct + '% (' + r.web + '/' + r.total + '명)';
  return nameList(b, links, intro, '💬 ' + cheer);
}

// 앱 페이지(12th/index.html)에서 멤버 명단과 응원 문구를 그대로 가져온다. 앱만 고치면 봇도 따라간다.
export function readApp(html) {
  const dir = html.match(/const MEMBER_DIRECTORY = (\[[\s\S]*?\n\]);/);
  const cheer = html.match(/function __opsMotivation\(yd\) \{[\s\S]*?\n\}/);
  if (!dir || !cheer) throw new Error('앱에서 명단이나 응원 문구를 못 찾음');
  const box = vm.createContext(Object.create(null));
  return {
    directory: JSON.parse(vm.runInContext('JSON.stringify(' + dir[1] + ')', box, { timeout: 1000 })),
    cheer: (day) => String(vm.runInContext('(' + cheer[0] + ')(' + Number(day) + ')', box, { timeout: 1000 })),
  };
}
// 운영팀과 숨긴 계정은 빼고, 부르는 이름은 카톡 표시 이름 우선
export function applyDirectory(rows, directory) {
  const by = new Map(directory.map((m) => [m.name, m]));
  return rows.map((r) => ({ r, m: by.get(r.member_key) || by.get(r.member_name) }))
    .filter(({ m }) => !(m && (m.isStaff || m.isOperator || m.hidden || m.ghost || m.memberHidden)))
    .map(({ r, m }) => (m?.kakao ? { ...r, label: m.kakao } : r));
}

// 지금 보내야 할 것. 정시에서 graceMin 분이 지나면 뒷북이라 건너뛴다.
export function due(now, start, sent, slots, graceMin = 20) {
  const { ymd, minutes } = kst(now);
  const day = dayOn(start, ymd);
  if (!day) return [];
  return Object.entries(slots).filter(([name, hhmm]) => {
    const [h, m] = hhmm.split(':').map(Number);
    const late = minutes - (h * 60 + m);
    return late >= 0 && late < graceMin && !sent[ymd + ':' + name];
  }).map(([name]) => ({ name, day, id: ymd + ':' + name }));
}
