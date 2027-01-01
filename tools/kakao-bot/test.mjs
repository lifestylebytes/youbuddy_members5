import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as c from './core.mjs';
const S = '2027-01-11';
const r = (k, days, tz = '+0h') => ({ member_key: k, member_name: k, english_name: k, verified_days: days, timezone_text: tz });
const at = (s) => new Date(s + '+09:00');

test('Day 계산: 주말과 기수 밖은 0', () => {
  assert.equal(c.dayOn(S, '2027-01-11'), 1);
  assert.equal(c.dayOn(S, '2027-01-16'), 0);
  assert.equal(c.dayOn(S, '2027-01-18'), 6);
  assert.equal(c.dayOn(S, '2027-02-05'), 20);
  assert.equal(c.dayOn(S, '2027-02-08'), 0);
  assert.equal(c.dayOn(S, '2027-01-10'), 0);
});
test('분류: 완료, 녹음만, 앱만, 둘 다, 쉬는 중', () => {
  const rows = [r('done', [1, 2, 3, 4, 5]), r('rec', [5]), r('web', [4]), r('both', [4]), r('rest', [])];
  const b = c.buckets(rows, { d5: { done: true, web: true } }, 5, S, at('2027-01-15T22:00:00'));
  assert.deepEqual(Object.fromEntries(Object.entries(b).map(([k, v]) => [k, v.map((x) => x.member_key)])),
    { both: ['both'], recOnly: ['rec'], webOnly: ['web'], done: ['done'], waiting: [], resting: ['rest'] });
});
test('녹음 체크를 못 읽으면 앱 인증만 본다', () => {
  const b = c.buckets([r('a', [1]), r('b', [])], null, 1, S, at('2027-01-11T22:00:00'));
  assert.equal(b.done.length, 1); assert.equal(b.both.length, 1); assert.equal(b.recOnly.length, 0);
});
test('시차: 미국은 대기, 1시간 차이는 부른다', () => {
  const b = c.buckets([r('us', [], '-14h'), r('cn', [], '-1h')], {}, 1, S, at('2027-01-11T22:00:00'));
  assert.deepEqual([b.waiting[0].member_key, b.both[0].member_key], ['us', 'cn']);
  assert.equal(c.tzShiftMinutes('-3:30h'), -210); assert.equal(c.tzShiftMinutes('+5.5h'), 330);
});
test('40명이어도 멘션 15명, 글자 수 제한을 지키고 전원 한 번씩', () => {
  const rows = Array.from({ length: 40 }, (_, i) => r('Member' + i, []));
  const links = Object.fromEntries(rows.slice(0, 33).map((x) => [x.member_key, 'k-' + x.member_key]));
  const b = c.buckets(rows, {}, 1, S, at('2027-01-11T22:00:00'));
  const ms = c.reminder(b, 1, links);
  const ids = [];
  for (const m of ms) {
    const t = m.template.outputs[0].simpleText.text; const e = m.extra?.mentions || {};
    assert.ok(t.length <= c.MAX_TEXT); assert.ok(Object.keys(e).length <= 15);
    assert.deepEqual([...t.matchAll(/#mentions\.(\w+)/g)].map((x) => x[1]).sort(), Object.keys(e).sort());
    ids.push(...Object.values(e).map((x) => x.id));
  }
  assert.equal(new Set(ids).size, 33); assert.equal(ids.length, 33);
  const all = ms.map((m) => m.template.outputs[0].simpleText.text).join('\n');
  for (const x of rows.slice(33)) assert.ok(all.includes(x.english_name));
});
test('보낼 시각: 정시 한 번만, 20분 지나면 건너뜀, 주말 없음', () => {
  const slots = { morning: '07:00', night: '22:00' };
  assert.equal(c.due(at('2027-01-11T06:59:00'), S, {}, slots).length, 0);
  assert.equal(c.due(at('2027-01-11T07:00:10'), S, {}, slots)[0].name, 'morning');
  assert.equal(c.due(at('2027-01-11T07:01:00'), S, { '2027-01-11:morning': 1 }, slots).length, 0);
  assert.equal(c.due(at('2027-01-11T07:25:00'), S, {}, slots).length, 0);
  assert.equal(c.due(at('2027-01-16T22:00:00'), S, {}, slots).length, 0);
});
test('연결 명령과 이름 찾기', () => {
  assert.deepEqual(c.parseCommand('@유비챌출석봇 연결 Bu ddy'), { name: '연결', arg: 'Bu ddy' });
  assert.deepEqual(c.parseCommand('@버디버디 연결 Buddy'), { name: '연결', arg: 'Buddy' });
  assert.deepEqual(c.parseCommand('@유비챌 도움말'), { name: '도움말', arg: '' });
  assert.deepEqual(c.parseCommand('연결 Buddy'), { name: '연결', arg: 'Buddy' });
  assert.equal(c.parseCommand('안녕하세요'), null);
  const rows = [r('Buddy', []), r('Sue', []), { ...r('x', []), english_name: 'Sue' }];
  assert.equal(c.findMember(rows, 'buddy').member.member_key, 'Buddy');
  assert.equal(c.findMember(rows, 'Sue').error, 'many');
  assert.equal(c.findMember(rows, 'none').error, 'none');
});
test('운영팀과 시스템 계정은 빠진다', () => {
  assert.deepEqual(c.people([r('유버디', []), r('__recording_checks__', []), r('a', [])], ['유버디']).map((x) => x.member_key), ['a']);
});
test('어제 인증률: 쉬는 분은 분모에서 빠지고 녹음만 안 한 분은 인증으로 센다', () => {
  const rows = [r('done', [5]), r('rec', [5]), r('both', [4]), r('rest', [])];
  const b = c.buckets(rows, { d5: { done: true } }, 5, S, at('2027-01-18T07:00:00'));
  assert.deepEqual(c.rate(b), { total: 3, web: 2, pct: 66.7 });
  const t = c.yesterday(b, 5, {}, { start: S, cohort: '12기', cheer: '파이팅' })[0].template.outputs[0].simpleText.text;
  assert.ok(t.startsWith('🌅 어제 (2027-01-15, Day 5) 12기 인증률: 66.7% (2/3명)') && t.endsWith('💬 파이팅'));
});
test('실제 12기 앱에서 명단과 응원 문구를 읽는다', () => {
  const app = c.readApp(fs.readFileSync(new URL('../../12th/index.html', import.meta.url), 'utf8'));
  assert.ok(app.directory.some((m) => m.isStaff));
  for (let d = 1; d <= 20; d += 1) assert.ok(app.cheer(d).length > 10);
  const staff = app.directory.find((m) => m.isStaff).name;
  const rows = c.applyDirectory([r(staff, []), r('a', [])], [...app.directory, { name: 'a', kakao: '카톡이름' }]);
  assert.deepEqual(rows.map((x) => x.label), ['카톡이름']);
});
