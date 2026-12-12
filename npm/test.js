'use strict';
// Run with: node test.js
const assert = require('assert');
const d = require('./index.js');

let n = 0;
function check(label, fn) { fn(); n += 1; process.stdout.write(`ok ${label}\n`); }

// The cases below are the same ones the Python package is tested on, so the
// two halves cannot drift apart. Each expected date was worked out by hand
// from the statute quoted in the record.
const CASES = [
  // 14 business days from Mon 4 Jan 2027, skipping MLK Day on 18 Jan
  ['security-deposit-return', 'Arizona', '2027-01-04', null, '2027-01-25', 'business_days'],
  // 30 calendar days from 1 Mar 2027
  ['data-breach-notice', 'Florida', '2027-03-01', null, '2027-03-31', 'calendar_days'],
  // six months from 31 Jan 2027, clamped to the end of July
  ['tort-claim-notice', 'California', '2027-01-31', 'death, personal injury', '2027-07-31', 'months'],
  // 10 weekdays BEFORE a 19 Jul 2027 start. Alabama's form says weekdays, and
  // its record says so, which means observed 4 July (Mon 5th) still counts.
  ['asbestos-notice', 'Alabama', '2027-07-19', null, '2027-07-05', 'weekdays'],
  // 10 business days BEFORE a 19 Jul 2027 start, skipping observed 4 July
  ['asbestos-notice', 'Arizona', '2027-07-19', null, '2027-07-02', 'business_days'],
  // five business days from Mon 4 Jan 2027
  ['insurance-claim-decision', 'Texas', '2027-01-04', 'pay accepted', '2027-01-11', 'business_days'],
];

check('every case computes the date worked out by hand', () => {
  for (const [event, jur, trigger, variant, expected, unit] of CASES) {
    const r = d.dueDate(event, jur, trigger, variant);
    assert.strictEqual(r.due, expected, `${event}/${jur}: ${r.due} != ${expected}`);
    assert.strictEqual(r.unit, unit);
    assert.ok(r.source_quote && r.source_quote.length > 20, 'every answer quotes its source');
    assert.ok(r.citation, 'every answer cites a statute');
  }
});

check('a state code and a second spelling of a place both resolve', () => {
  const full = d.dueDate('security-deposit-return', 'Arizona', '2027-01-04');
  const code = d.dueDate('security-deposit-return', 'AZ', '2027-01-04');
  assert.strictEqual(code.due, full.due);
  assert.strictEqual(code.jurisdiction, 'Arizona');
  // the District of Columbia is spelled two ways across the source datasets
  // and must be one jurisdiction here
  const a = d.dueDate('mechanics-lien-recording', 'District of Columbia', '2027-01-04');
  const b = d.dueDate('mechanics-lien-recording', 'Washington D.C.', '2027-01-04');
  const c = d.dueDate('mechanics-lien-recording', 'DC', '2027-01-04');
  assert.strictEqual(a.due, b.due);
  assert.strictEqual(a.due, c.due);
  assert.ok(!d.jurisdictions().includes('Washington D.C.'), 'only one name for one place');
});

check('a deadline stated in words returns no date and says why', () => {
  const r = d.dueDate('data-breach-notice', 'Michigan', '2027-03-01');
  assert.strictEqual(r.due, null);
  assert.strictEqual(r.computable, false);
  assert.ok(/words/.test(r.why_not_computable));
  assert.ok(r.stated.length > 0, 'the statute\'s own words are given instead');
});

check('a two-limb deadline is refused rather than half-computed', () => {
  // "within seven working days OR the next regular payday, whichever is
  // sooner": the second limb turns on the employer's pay cycle
  const r = d.dueDate('final-pay-involuntary', 'Arizona', '2027-01-04');
  assert.strictEqual(r.due, null);
  assert.ok(/pay cycle/.test(r.why_not_computable));
  // only the states that fix a plain number compute at all
  const can = d.rules('final-pay-involuntary').filter((x) => x.computable);
  assert.deepStrictEqual(can.map((x) => x.jurisdiction), ['Texas']);
});

check('an outer limit says so', () => {
  const r = d.dueDate('data-breach-notice', 'Ohio', '2027-03-01');
  assert.strictEqual(r.limit_type, 'outer_limit');
  assert.ok(/outer limit/.test(r.note));
});

check('a state with several rules refuses to guess', () => {
  assert.throws(() => d.dueDate('tort-claim-notice', 'California', '2027-01-31'),
    (e) => e instanceof d.AmbiguousRule && e.variants.length > 1);
});

check('an unknown event and an unknown state each name what is held', () => {
  assert.throws(() => d.dueDate('no-such-event', 'Ohio', '2027-01-01'),
    (e) => e instanceof d.UnknownEvent && /events held are/.test(e.message));
  assert.throws(() => d.dueDate('security-deposit-return', 'Narnia', '2027-01-01'),
    (e) => e instanceof d.UnknownJurisdiction);
});

check('a bad date is refused, not guessed at', () => {
  assert.throws(() => d.dueDate('data-breach-notice', 'Florida', '1 March 2027'), d.DeadlineError);
  assert.throws(() => d.dueDate('data-breach-notice', 'Florida', '2027-02-30'), d.DeadlineError);
});

check('2027 federal holidays are the eleven, observed', () => {
  const h = d.federalHolidays(2027);
  assert.strictEqual(Object.keys(h).length, 11);
  assert.strictEqual(h['2027-01-18'], 'Birthday of Martin Luther King, Jr.');
  assert.strictEqual(h['2027-06-18'], 'Juneteenth National Independence Day'); // Sat 19th
  assert.strictEqual(h['2027-07-05'], 'Independence Day'); // Sun 4th
  assert.strictEqual(h['2027-11-25'], 'Thanksgiving Day');
  assert.strictEqual(h['2027-12-24'], 'Christmas Day'); // Sat 25th
});

check('a weekday count counts a weekday holiday, where the record says it does', () => {
  const r = d.dueDate('asbestos-notice', 'North Carolina', '2027-07-19');
  assert.strictEqual(r.unit, 'weekdays');
  assert.strictEqual(r.due, '2027-07-05'); // observed Independence Day, still counted
  assert.ok(/still counts/.test(r.note));
  assert.deepStrictEqual(r.holidays_skipped, []);
  // and the three that say so are the only ones counted this way
  assert.strictEqual(d.rules().filter((x) => x.unit === 'weekdays').length, 3);
});

check('a business-day count never lands on a weekend or holiday', () => {
  const h = d.federalHolidays(2027);
  for (const r of d.rules()) {
    if (!r.computable || r.unit !== 'business_days') continue;
    const got = d.dueDate(r.event, r.jurisdiction, '2027-01-04', r.variant);
    const day = new Date(`${got.due}T00:00:00Z`).getUTCDay();
    assert.ok(day !== 0 && day !== 6, `${r.event}/${r.jurisdiction} landed on a weekend`);
    assert.ok(!h[got.due], `${r.event}/${r.jurisdiction} landed on a holiday`);
  }
});

check('every computable rule answers, and no other rule returns a date', () => {
  let computable = 0;
  let words = 0;
  for (const r of d.rules()) {
    const got = d.dueDate(r.event, r.jurisdiction, '2027-03-01', r.variant);
    if (r.computable) { assert.ok(got.due, `${r.event}/${r.jurisdiction}`); computable += 1; }
    else { assert.strictEqual(got.due, null); words += 1; }
  }
  assert.ok(computable >= 570, `only ${computable} computable rules`);
  assert.ok(words >= 295, `only ${words} rules kept as words`);
  process.stdout.write(`   ${computable} rules computed a date, ${words} gave the statute's words\n`);
});

check('every event is described and holds jurisdictions', () => {
  const evs = d.events();
  assert.ok(evs.length >= 13);
  for (const e of evs) {
    assert.ok(e.what && e.what.length > 10);
    assert.ok(['after', 'before'].includes(e.direction));
    assert.ok(d.jurisdictions(e.event).length > 0);
  }
});

process.stdout.write(`\n${n} checks passed\n`);
