// 유비챌 출석봇 · 실행 파일. Node 22 이상, 설치할 패키지 없음.
//   node --env-file=.env bot.mjs            상시 실행
//   node --env-file=.env bot.mjs preview 3  Day 3 메시지를 화면에만 출력
// SEND=yes 일 때만 카카오로 실제 발송한다. 기본은 연습 모드.
import fs from 'node:fs';
import path from 'node:path';
import * as core from './core.mjs';

const env = process.env;
const DIR = import.meta.dirname;
const LIVE = env.SEND === 'yes';
const cfg = {
  token: env.KAKAO_BOT_TOKEN || '', room: env.ROOM_KEY || '',
  name: env.BOT_NAME || '버디버디',
  cohort: env.COHORT || '12기', start: env.START_DATE || '2027-01-11',
  sbUrl: env.SUPABASE_URL || '', sbKey: env.SUPABASE_ANON_KEY || '',
  exclude: (env.EXCLUDE || '유버디').split(',').map((s) => s.trim()).filter(Boolean),
  app: env.APP_URL || 'https://youbuddy.co.kr/12th/',
  slots: { morning: env.MORNING_AT || '07:00', rate: env.RATE_AT || '07:00', night: env.NIGHT_AT || '22:00' },
  morningFile: path.resolve(DIR, env.MORNING_FILE || '../../_archive/12기/공지대본/12기_유버디톡_모닝_스푼.json'),
  stateFile: path.resolve(DIR, env.STATE_FILE || 'state.json'),
};
const log = (...a) => console.log(new Date().toISOString(), ...a);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let state = { links: {}, sent: {} };
if (fs.existsSync(cfg.stateFile)) state = { ...state, ...JSON.parse(fs.readFileSync(cfg.stateFile, 'utf8')) };
function save() {
  fs.writeFileSync(cfg.stateFile + '.tmp', JSON.stringify(state, null, 2), { mode: 0o600 });
  fs.renameSync(cfg.stateFile + '.tmp', cfg.stateFile);
}

async function rpc(fn, body) {
  for (let i = 0; ; i += 1) {
    try {
      const res = await fetch(cfg.sbUrl + '/rest/v1/rpc/' + fn, {
        method: 'POST', signal: AbortSignal.timeout(20000),
        headers: { apikey: cfg.sbKey, Authorization: 'Bearer ' + cfg.sbKey, 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(fn + ' ' + res.status);
      return await res.json();
    } catch (e) { if (i >= 2) throw e; await sleep(3000 * (i + 1)); }
  }
}
async function members(exclude = cfg.exclude) {
  const rows = core.people(await rpc('get_cohort_member_summaries', { p_cohort: cfg.cohort }) || [], exclude);
  if (rows.length && !Array.isArray(rows[0].verified_days)) throw new Error('verified_days 없음');
  return rows;
}
async function checks() {
  try { return (await rpc('get_member_app_state', { p_cohort: cfg.cohort, p_member_key: '__recording_checks__' }))?.checks || {}; }
  catch (e) { log('녹음 체크를 못 읽어서 앱 인증만 봅니다', e.message); return null; }
}

async function readApp() {
  const res = await fetch(cfg.app, { signal: AbortSignal.timeout(30000) });
  if (!res.ok) throw new Error('앱 페이지 ' + res.status);
  return core.readApp(await res.text());
}

async function kakao(api, body, headers = {}) {
  if (!LIVE) { log('[연습] ' + api + '\n' + body.skillResponse.template.outputs[0].simpleText.text); return; }
  const res = await fetch('https://kapi.kakao.com/v1/bot/' + api, {
    method: 'POST', signal: AbortSignal.timeout(15000),
    headers: { Authorization: 'KakaoAK ' + cfg.token, 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  });
  const text = await res.text();
  let failed = 0;
  try { failed = JSON.parse(text).errorCount || 0; } catch { /* 본문이 JSON 이 아니면 상태 코드로만 판단 */ }
  if (!res.ok || failed) throw new Error(api + ' ' + res.status + ' ' + text.slice(0, 300));
}

async function build(slot, day, now) {
  if (slot === 'morning') {
    const body = JSON.parse(fs.readFileSync(cfg.morningFile, 'utf8')).morning[String(day)];
    if (!body) throw new Error('Day ' + day + ' 모닝 원고 없음');
    return [core.textResponse(body)];
  }
  const app = await readApp();
  const rows = core.applyDirectory(await members(), app.directory);
  if (!rows.length) throw new Error('멤버가 0명이라 보내지 않음');
  const target = slot === 'rate' ? day - 1 : day;
  if (target < 1) return [];
  const b = core.buckets(rows, await checks(), target, cfg.start, now);
  return slot === 'rate'
    ? core.yesterday(b, target, state.links, { start: cfg.start, cohort: cfg.cohort, cheer: app.cheer(target) })
    : core.reminder(b, target, state.links);
}
let ticking = false;
async function tick() {
  if (ticking) return;
  ticking = true;
  try {
    const now = new Date();
    for (const job of core.due(now, cfg.start, state.sent, cfg.slots)) {
      try {
        const messages = await build(job.name, job.day, now);
        state.sent[job.id] = now.toISOString(); save();   // 먼저 기록: 중복 발송보다 한 번 빠지는 게 낫다
        for (const skillResponse of messages) { await kakao('send_message', { botGroupKey: cfg.room, skillResponse }); await sleep(500); }
        log('완료', job.id, messages.length + '통');
      } catch (e) { log('실패', job.id, e.message); }
    }
  } finally { ticking = false; }
}

async function onMessage(d) {
  if (cfg.room && d.botGroupKey !== cfg.room) return;
  if (!cfg.room) log('이 방의 ROOM_KEY =', d.botGroupKey);
  const cmd = core.parseCommand(d.content);
  if (!d.callbackToken) return;
  let text = core.help(cfg.name);
  if (cmd?.name === '연결') {
    const { member, error } = core.findMember(await members([]), cmd.arg);   // 운영팀도 연결은 된다 (호명만 안 함)
    const owner = member && state.links[member.member_key];
    if (error === 'many') text = '같은 이름이 있어서 제가 헷갈려요 ㅎㅎ 유버디 1:1 챗으로 알려주시면 연결해드릴게요!';
    else if (error) text = '앱에서 그 이름을 못 찾았어요. 앱에 적은 닉네임 그대로 한 번만 더 보내주세요 :)\n(예: 연결 Buddy)';
    else if (owner && owner !== d.botUserKey) text = '이미 연결된 이름이에요. 본인이시면 유버디 1:1 챗으로 알려주세요!';
    else {
      for (const k of Object.keys(state.links)) if (state.links[k] === d.botUserKey) delete state.links[k];
      state.links[member.member_key] = d.botUserKey; save();
      text = '연결됐어요, ' + (member.english_name || member.member_name) + '님! 밤 10시에 아직 인증 전이면 살짝 불러드릴게요 🧡';
    }
  }
  await kakao('callback', { skillResponse: core.textResponse(text) }, { 'X-Bot-Callback-Token': d.callbackToken });
}

function connect(session = {}, wait = 1000) {
  const ws = new WebSocket(env.GATEWAY_URL || 'wss://bot-gateway.kakao.com/gateway');
  let beat, acked = true, up = false;
  ws.onmessage = (ev) => {
    const p = JSON.parse(ev.data);
    if (p.s != null) session.seq = p.s;
    if (p.op === 10) {
      ws.send(JSON.stringify(session.id
        ? { op: 6, d: { token: cfg.token, session_id: session.id, seq: session.seq || 0 } }
        : { op: 2, d: { token: cfg.token } }));
      beat = setInterval(() => {
        if (!acked) { ws.close(); return; }
        acked = false; ws.send(JSON.stringify({ op: 1 }));
      }, p.d.heartbeat_interval * 0.9);
    } else if (p.op === 3) { session.id = p.d.session_id; session.seq = 0; up = true; log('카카오 연결됨'); }
    else if (p.op === 11) { acked = true; up = true; }
    else if (p.op === 0) {
      up = true;
      if (p.t === 'ENTRANCE') log('방에 초대됨, ROOM_KEY =', p.d.botGroupKey);
      if (p.t === 'MESSAGE_CREATE') onMessage(p.d).catch((e) => log('답장 실패', e.message));
    }
  };
  ws.onerror = () => {};
  ws.onclose = (ev) => {
    clearInterval(beat);
    if ([4001, 4003, 4004].includes(ev.code)) { log('연결 중단', ev.code, '토큰 또는 중복 실행 확인'); process.exit(1); }
    if (ev.code === 4009 || (session.id && !up)) session = {};
    const next = up ? 1000 : Math.min(wait * 2, 30000);
    log('끊김', ev.code, next / 1000 + '초 뒤 재연결');
    setTimeout(() => connect(session, next), next);
  };
}

if (process.argv[2] === 'preview') {
  const day = Number(process.argv[3] || 1);
  const at = new Date(core.dayDate(cfg.start, day) + 'T22:00:00+09:00');
  for (const slot of ['morning', 'rate', 'night']) {
    try { for (const m of await build(slot, day, at)) console.log('--- ' + slot + '\n' + m.template.outputs[0].simpleText.text); }
    catch (e) { console.log('--- ' + slot + ': ' + e.message); }
  }
} else {
  if (LIVE && !(cfg.token && cfg.room)) { console.error('실제 발송에는 KAKAO_BOT_TOKEN 과 ROOM_KEY 가 필요합니다'); process.exit(1); }
  log('시작', cfg.cohort, LIVE ? '실제 발송' : '연습 모드 (보내지 않음)');
  setInterval(tick, 30000); tick();
  if (cfg.token) connect();
}
