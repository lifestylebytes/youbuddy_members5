// 유비챌 출석봇 · 계산과 문구 (네트워크 없음, test.mjs 로 검증)
// 기준은 앱의 vsCopyBuckets (12th/index.html) 와 같다: 쉬는 분(4일 연속 미인증)은 부르지 않고, 시차 대기 중인 분도 뺀다.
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

// links: { member_key: botUserKey }. 연결 안 한 분은 이름만 적는다 (멘션 알림 없음).
export function reminder(b, day, links) {
  const intro = 'Day ' + day + ' 리마인드예요 :)\n자정까지 2시간 남았어요!';
  const outro = '오늘 못 하셔도 괜찮아요. 나중에 채우면 1일로 인정돼요 (지각으로 표시) 🧡';
  const groups = [['📖 앱 인증 + 녹음', b.both], ['🎤 녹음만 하면 끝', b.recOnly], ['📖 앱 인증만 하면 끝', b.webOnly]].filter(([, l]) => l.length);
  if (!groups.length) return [simple('Day ' + day + ', 오늘 분량 다들 끝내셨어요! 👏\n편하게 쉬세요 🧡')];
  const out = [];
  let text = intro, mentions = {}, count = 0;
  const flush = () => { out.push(simple(text, mentions)); text = ''; mentions = {}; count = 0; };
  for (const [title, list] of groups) {
    let head = true;
    for (const r of list) {
      const id = links[r.member_key];
      const label = r.english_name || r.member_name;
      const key = 'u' + count;
      const piece = id ? '{{#mentions.' + key + '}}' : label;
      const lead = head ? (text ? '\n\n' : '') + title + '\n' : ' ';
      if ((id && count >= MAX_MENTIONS) || (text + lead + piece).length > MAX_TEXT) {
        flush();
        text = title + '\n' + (id ? '{{#mentions.u0}}' : label);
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
