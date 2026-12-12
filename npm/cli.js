#!/usr/bin/env node
'use strict';
// us-legal-deadlines <event> <jurisdiction> <YYYY-MM-DD> [variant]
//   us-legal-deadlines --events
//   us-legal-deadlines --states <event>
const d = require('./index.js');

const USAGE = `us-legal-deadlines — a state, an event and a date in, the due date out

  us-legal-deadlines <event> <state> <YYYY-MM-DD> [variant]
  us-legal-deadlines --events            every event, with what is due
  us-legal-deadlines --states <event>    the states held for one event
  --json                                 print the whole answer as JSON

Example:
  us-legal-deadlines security-deposit-return Arizona 2027-01-04
`;

function main(argv) {
  const json = argv.includes('--json');
  const args = argv.filter((a) => a !== '--json');

  if (!args.length || args[0] === '-h' || args[0] === '--help') {
    process.stdout.write(USAGE);
    return 0;
  }
  if (args[0] === '--events') {
    for (const e of d.events()) {
      process.stdout.write(
        `${e.event}\n    ${e.what}\n    counted ${e.direction} ${e.trigger}; ` +
        `${d.jurisdictions(e.event).length} jurisdictions\n`);
    }
    return 0;
  }
  if (args[0] === '--states') {
    if (!args[1]) { process.stderr.write('--states needs an event\n'); return 2; }
    process.stdout.write(d.jurisdictions(args[1]).join('\n') + '\n');
    return 0;
  }

  const [event, state, date, variant] = args;
  if (!event || !state || !date) { process.stdout.write(USAGE); return 2; }
  const r = d.dueDate(event, state, date, variant);
  if (json) {
    process.stdout.write(JSON.stringify(r, null, 2) + '\n');
    return r.due ? 0 : 1;
  }
  if (!r.due) {
    process.stdout.write(
      `No date can be computed. ${r.why_not_computable}.\n` +
      `${r.jurisdiction} states: "${r.stated}"\n` +
      `${r.citation || ''}\n${r.record_url || ''}\n`);
    return 1;
  }
  const edge = r.limit_type === 'outer_limit' ? ' (outer limit — see the note)' : '';
  process.stdout.write(
    `${r.due}${edge}\n` +
    `${r.count} ${r.unit.replace('_', ' ')} ${r.direction} ${r.trigger_date} ` +
    `(${r.clock_starts})\n` +
    (r.holidays_skipped.length ? `holidays skipped: ${r.holidays_skipped.join(', ')}\n` : '') +
    (r.note ? `note: ${r.note}\n` : '') +
    `${r.citation || ''}\n"${r.stated}"\n${r.record_url || ''}\n`);
  return 0;
}

try {
  process.exitCode = main(process.argv.slice(2));
} catch (err) {
  process.stderr.write(`${err.message}\n`);
  process.exitCode = 2;
}
