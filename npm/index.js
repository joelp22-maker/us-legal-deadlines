'use strict';
// US legal deadlines: a state, an event and a date in, the due date out.
// Every answer carries the statute citation and the sentence the deadline was
// read from. Where a statute states the deadline in words rather than a number
// of days ("without unreasonable delay"), no date is returned and the words
// are given instead.
//
// This is published data and arithmetic, not legal advice.

const DATA = require('./deadlines.json');
const EVENTS = DATA.events;
const RULES = DATA.rules;
// "AZ" for Arizona, and "Washington D.C." for the District of Columbia, which
// two of the source datasets spell differently
const ALIASES = DATA.aliases || {};

class DeadlineError extends Error {}
class UnknownEvent extends DeadlineError {}
class UnknownJurisdiction extends DeadlineError {}
class AmbiguousRule extends DeadlineError {
  constructor(message, variants) {
    super(message);
    this.variants = variants;
  }
}

// ----------------------------------------------------------------- dates
// Dates are held as UTC so no local time zone can shift a due date.
function mkDate(y, m, d) {
  return new Date(Date.UTC(y, m - 1, d));
}
function iso(d) {
  return d.toISOString().slice(0, 10);
}
function parseDate(value) {
  if (value instanceof Date) {
    return mkDate(value.getUTCFullYear(), value.getUTCMonth() + 1, value.getUTCDate());
  }
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value).trim());
  if (!m) throw new DeadlineError(`date must be YYYY-MM-DD or a Date, not ${JSON.stringify(value)}`);
  const d = mkDate(Number(m[1]), Number(m[2]), Number(m[3]));
  if (iso(d) !== `${m[1]}-${m[2]}-${m[3]}`) {
    throw new DeadlineError(`${m[0]} is not a real date`);
  }
  return d;
}
function addDays(d, n) {
  return new Date(d.getTime() + n * 86400000);
}
function daysInMonth(y, m) {
  return new Date(Date.UTC(y, m, 0)).getUTCDate();
}
function addMonths(d, months) {
  let total = d.getUTCMonth() + months;
  const y = d.getUTCFullYear() + Math.floor(total / 12);
  const m = ((total % 12) + 12) % 12 + 1;
  return mkDate(y, m, Math.min(d.getUTCDate(), daysInMonth(y, m)));
}

// ----------------------------------------------------------------- holidays
function nthWeekday(year, month, weekday, n) {
  let d = mkDate(year, month, 1);
  d = addDays(d, (weekday - d.getUTCDay() + 7) % 7);
  return addDays(d, 7 * (n - 1));
}
function lastWeekday(year, month, weekday) {
  const d = mkDate(year, month, daysInMonth(year, month));
  return addDays(d, -((d.getUTCDay() - weekday + 7) % 7));
}

// The eleven US federal holidays for a year, as observed (5 U.S.C. 6103): a
// holiday on a Saturday is observed the Friday before, one on a Sunday the
// Monday after. State and local holidays are not here, and a statute may
// count a different set.
function federalHolidays(year) {
  const out = {};
  const fixed = [
    [1, 1, "New Year's Day"],
    [6, 19, 'Juneteenth National Independence Day'],
    [7, 4, 'Independence Day'],
    [11, 11, 'Veterans Day'],
    [12, 25, 'Christmas Day'],
  ];
  for (const [m, day, name] of fixed) {
    let d = mkDate(year, m, day);
    if (d.getUTCDay() === 6) d = addDays(d, -1);
    else if (d.getUTCDay() === 0) d = addDays(d, 1);
    out[iso(d)] = name;
  }
  out[iso(nthWeekday(year, 1, 1, 3))] = 'Birthday of Martin Luther King, Jr.';
  out[iso(nthWeekday(year, 2, 1, 3))] = "Washington's Birthday";
  out[iso(lastWeekday(year, 5, 1))] = 'Memorial Day';
  out[iso(nthWeekday(year, 9, 1, 1))] = 'Labor Day';
  out[iso(nthWeekday(year, 10, 1, 2))] = 'Columbus Day';
  out[iso(nthWeekday(year, 11, 4, 4))] = 'Thanksgiving Day';
  const keys = Object.keys(out).sort();
  const sorted = {};
  for (const k of keys) sorted[k] = out[k];
  return sorted;
}

function countFrom(start, count, unit, direction) {
  const step = direction === 'after' ? 1 : -1;
  const skipped = [];
  if (unit === 'calendar_days') return [addDays(start, step * count), skipped];
  if (unit === 'months') return [addMonths(start, step * count), skipped];
  if (unit === 'years') return [addMonths(start, step * count * 12), skipped];
  if (unit === 'weekdays') {
    // Monday to Friday; a public holiday falling on a weekday still counts,
    // which is what the three records using this unit say in so many words
    let d = start;
    let left = count;
    while (left > 0) {
      d = addDays(d, step);
      const dow = d.getUTCDay();
      if (dow !== 0 && dow !== 6) left -= 1;
    }
    return [d, skipped];
  }
  if (unit === 'business_days') {
    const cache = {};
    let d = start;
    let left = count;
    while (left > 0) {
      d = addDays(d, step);
      const dow = d.getUTCDay();
      if (dow === 0 || dow === 6) continue;
      const y = d.getUTCFullYear();
      if (!cache[y]) cache[y] = federalHolidays(y);
      if (cache[y][iso(d)]) skipped.push(iso(d));
      else left -= 1;
    }
    return [d, skipped];
  }
  throw new DeadlineError(`unknown unit ${JSON.stringify(unit)}`);
}

// ----------------------------------------------------------------- lookup
function slug(name) {
  const key = String(name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return ALIASES[key] || key;
}
function unknownEvent(event) {
  return `no rules are held for event ${JSON.stringify(event)}; the events held are ` +
    Object.keys(EVENTS).sort().join(', ');
}

function events() {
  return Object.keys(EVENTS).sort().map((k) => Object.assign({}, EVENTS[k]));
}

function jurisdictions(event) {
  if (event != null && !EVENTS[event]) throw new UnknownEvent(unknownEvent(event));
  const seen = new Set();
  for (const r of RULES) {
    if (event == null || r.event === event) seen.add(r.jurisdiction);
  }
  return Array.from(seen).sort();
}

function rules(event, jurisdiction) {
  if (event != null && !EVENTS[event]) throw new UnknownEvent(unknownEvent(event));
  const want = jurisdiction ? slug(jurisdiction) : null;
  return RULES.filter((r) => (event == null || r.event === event) &&
    (want == null || r.jurisdiction_id === want)).map((r) => Object.assign({}, r));
}

// event, jurisdiction, triggerDate -> when it is due.
// For an event whose direction is "before", triggerDate is the date the work
// is planned to start and the answer is the last day notice may be given.
function dueDate(event, jurisdiction, triggerDate, variant) {
  if (!EVENTS[event]) throw new UnknownEvent(unknownEvent(event));
  const want = slug(jurisdiction);
  let found = RULES.filter((r) => r.event === event && r.jurisdiction_id === want);
  if (!found.length) {
    throw new UnknownJurisdiction(
      `no ${event} rule is held for ${JSON.stringify(jurisdiction)}; ` +
      `${jurisdictions(event).length} jurisdictions are held for that event`);
  }
  const names = () => found.map((r) => r.variant || '(unnamed)').sort().join('; ');
  if (variant != null) {
    const needle = String(variant).toLowerCase();
    // an exact variant name wins, so a name that is also the start of a
    // longer one is not ambiguous
    let narrowed = found.filter((r) => (r.variant || '').toLowerCase() === needle);
    if (!narrowed.length) {
      narrowed = found.filter((r) => (r.variant || '').toLowerCase().includes(needle));
    }
    if (!narrowed.length) {
      throw new AmbiguousRule(
        `no ${event} rule for ${jurisdiction} matches variant ` +
        `${JSON.stringify(variant)}; the variants held are ${names()}`,
        found.map((r) => r.variant));
    }
    found = narrowed;
  }
  if (found.length > 1) {
    throw new AmbiguousRule(
      `${jurisdiction} holds ${found.length} ${event} rules; pass a variant ` +
      `to say which: ${names()}`, found.map((r) => r.variant));
  }

  const rule = found[0];
  const start = parseDate(triggerDate);
  const answer = {
    event,
    event_is: EVENTS[event].what,
    jurisdiction: rule.jurisdiction,
    variant: rule.variant,
    trigger_date: iso(start),
    clock_starts: rule.trigger,
    direction: rule.direction,
    computable: rule.computable,
    due: null,
    count: rule.count,
    unit: rule.unit,
    limit_type: rule.limit_type,
    stated: rule.stated,
    citation: rule.citation,
    source: rule.source,
    source_quote: rule.source_quote,
    record_url: rule.record_url,
    note: rule.note,
    why_not_computable: rule.why_not_computable,
    holidays_skipped: [],
  };
  if (!rule.computable) return answer;
  const [due, skipped] = countFrom(start, rule.count, rule.unit, rule.direction);
  answer.due = iso(due);
  answer.holidays_skipped = skipped;
  answer.days_from_trigger = Math.round((due - start) / 86400000);
  if (rule.limit_type === 'outer_limit') {
    answer.note = (answer.note ? answer.note + ' ' : '') +
      'This is the outer limit. The statute also requires the notice to be ' +
      'given sooner where it can be, in the words quoted.';
  }
  return answer;
}

module.exports = {
  dueDate, events, jurisdictions, rules, federalHolidays,
  DeadlineError, UnknownEvent, UnknownJurisdiction, AmbiguousRule,
  version: '0.1.0',
};
