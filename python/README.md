# us-legal-deadlines

A state, an event and the date the clock started in; the due date out, with the
statute citation and the sentence the deadline was read from.

```js
const { dueDate } = require('us-legal-deadlines');
dueDate('security-deposit-return', 'Arizona', '2027-01-04').due;   // '2027-01-25'
```
```python
from us_legal_deadlines import due_date
due_date("security-deposit-return", "Arizona", "2027-01-04")["due"]  # '2027-01-25'
```

On the command line, which is the quickest way for an agent to ask:

```
$ npx us-legal-deadlines security-deposit-return Arizona 2027-01-04
2027-01-25
14 business days after 2027-01-04 (after termination of the tenancy and
delivery of possession and demand by the tenant)
holidays skipped: 2027-01-18
note: the source excludes weekends and holidays from the count, so this is
counted in business days
Ariz. Rev. Stat. § 33-1321(D)
"fourteen days"
https://referencesource.org/security-deposit-return-deadlines-by-state/arizona/
```

`--events` lists every event with what is due, `--states <event>` the states
held for one, and `--json` prints the whole answer. The exit status is 0 for a
date, 1 where the statute states none, and 2 for a bad question.

Or ask it without installing anything:
**[the deadline calculator](https://huggingface.co/spaces/referencesource/legal-deadline-calculator)**
runs this package's own `index.js` in your browser, over this same
`deadlines.json`. No server, and nothing typed there leaves the machine.

Arizona's statute gives fourteen days "excluding Saturdays, Sundays or other
legal holidays", so that answer counts business days and skips Martin Luther
King Day on 18 January 2027.

## What it holds

883 rules over 13 events and 52 jurisdictions — the 50 states, the District of
Columbia, and one federal row in `asbestos-notice`. **580 compute a date. The
other 303 do not, and say so**: where a statute states its
deadline in words — "without unreasonable delay", "promptly", "as soon as
practicable" — no date is returned, `computable` is `false`,
`why_not_computable` says why, and `stated` gives the statute's own words.

| event | what is due | jurisdictions | rules | compute a date |
|---|---|---|---|---|
| `asbestos-notice` | written notice to the state before asbestos work or demolition | 52 | 52 | 41 |
| `construction-payment-gc-to-sub` | general contractor must pay the subcontractor | 43 | 43 | 39 |
| `construction-payment-owner-to-gc` | owner must pay the general contractor on a private project | 43 | 43 | 37 |
| `data-breach-notice` | notice to affected individuals after a data breach | 39 | 39 | 17 |
| `disease-reporting` | report a notifiable disease or condition to the health authority | 4 | 335 | 161 |
| `final-pay-involuntary` | employer must pay final wages to a discharged employee | 34 | 34 | 1 |
| `final-pay-voluntary` | employer must pay final wages to an employee who quits | 34 | 34 | 0 |
| `insurance-claim-decision` | insurer must accept, deny or act on a claim | 18 | 61 | 50 |
| `mechanics-lien-recording` | general contractor must record a mechanics lien | 51 | 51 | 50 |
| `mechanics-lien-recording-sub` | subcontractor or supplier must record a mechanics lien | 51 | 51 | 49 |
| `security-deposit-return` | landlord must return or account for a residential security deposit | 31 | 31 | 31 |
| `tort-claim-notice` | notice of claim against a state or local government body | 35 | 96 | 93 |
| `vehicle-title-transfer` | buyer must apply to transfer a vehicle title | 13 | 13 | 11 |

**Coverage is uneven and the table says so.** Mechanics liens cover all 51;
`disease-reporting` holds four states (Texas, Utah, Georgia and Kansas) with
80-odd notifiable conditions each, so its 335 rules are conditions, not states;
`insurance-claim-decision` holds 18 states with several obligations each.
`jurisdictions(event)` lists exactly what is held, and asking for a state that
is not held raises `UnknownJurisdiction` naming how many are — the package never
answers for a state it does not hold.

Two of those events compute almost nothing, on purpose. **`final-pay-voluntary`
computes none of its 34 and `final-pay-involuntary` one of 34**, because nearly
every final-paycheck statute says "within N days *or* the next regular payday,
whichever is sooner" — the second limb turns on the employer's own pay cycle,
which the statute does not fix, so a date from the first limb alone would be
wrong. Those rows return the statute's words and its citation, which is the
honest answer to "when is final pay due in Arizona".

`asbestos-notice` counts **backwards**: the trigger date is when the work is
planned to start, and the answer is the last day notice may be given. Its
`direction` is `"before"`; every other event's is `"after"`.

## What every answer carries

```json
{
  "due": "2027-01-25",
  "computable": true,
  "count": 14, "unit": "business_days", "direction": "after",
  "limit_type": "deadline",
  "jurisdiction": "Arizona",
  "stated": "fourteen days",
  "clock_starts": "after termination of the tenancy and delivery of possession and demand by the tenant",
  "citation": "Ariz. Rev. Stat. § 33-1321(D)",
  "source": "https://www.azleg.gov/ars/33/01321.htm",
  "source_quote": "Within fourteen days, excluding Saturdays, Sundays or other legal holidays, after termination of the tenancy ...",
  "record_url": "https://referencesource.org/security-deposit-return-deadlines-by-state/arizona/",
  "note": "the source excludes weekends and holidays from the count, so this is counted in business days",
  "holidays_skipped": ["2027-01-18"],
  "days_from_trigger": 21
}
```

`limit_type` is `"outer_limit"` where the statute asks for notice sooner if it
can be given sooner and names a number only as the furthest edge — most data
breach statutes read that way. A computed outer limit is not a safe plan.

`unit` is one of `calendar_days`, `business_days`, `weekdays`, `months`,
`years`. `weekdays` is Monday to Friday **counting** a public holiday that
falls on one: three asbestos records say in so many words that a weekday
holiday still counts, and skipping it would give a later date than the state's
own rule. Months
and years land on the same day of the month, clamped to the month's last day,
so six months from 31 January 2027 is 31 July 2027.

## Naming a state

A USPS code works as well as a name, and the District of Columbia answers to
all of its spellings, because two of the source datasets write it differently:

```js
dueDate('mechanics-lien-recording', 'AZ', '2027-01-04').due;              // same as 'Arizona'
dueDate('mechanics-lien-recording', 'Washington D.C.', '2027-01-04').due; // same as 'DC'
```

An alias is only shipped where that jurisdiction actually holds a rule, so no
alias points at nothing. `jurisdictions()` lists the names held, one per place.

## Several rules for one state

A state can have more than one rule for an event — California has six for
`tort-claim-notice`, one per kind of claim and one for the deadline to sue.
Asking without saying which raises `AmbiguousRule`, whose `variants` lists the
names; pass the name, or any part of it, as `variant`.

```python
due_date("tort-claim-notice", "California", "2027-01-31",
         variant="death, personal injury")["due"]      # '2027-07-31'
```

`rules(event, jurisdiction)` returns every rule held, `events()` describes each
event, `jurisdictions(event)` lists the states held for one.

## Business days and holidays

A `business_days` count skips Saturdays, Sundays and the eleven US federal
holidays as observed under 5 U.S.C. 6103 — a Saturday holiday on the Friday
before, a Sunday holiday on the Monday after. `federalHolidays(year)` /
`federal_holidays(year)` returns them. **State and local holidays are not in
that list**, and a statute may count a different set; where it names its own,
the record's `source_quote` says so.

## What this is not

Published data and arithmetic, not legal advice. A statute can toll a period,
extend it for a minor or an incapacity, move it when the last day falls on a
weekend, or change how it is counted, in ways no record of its text shows. The
`source_quote` on every answer is there so you can check the reading yourself,
and `record_url` goes to the full record with every field.

## Where it comes from

Built from the public records at [referencesource.org](https://referencesource.org/),
each read from the statute or regulation it quotes:
[security deposits](https://referencesource.org/security-deposit-return-deadlines-by-state/),
[tort claim notice](https://referencesource.org/government-tort-claim-notice-deadlines-by-state/),
[data breach clocks](https://referencesource.org/data-breach-notification-clocks/),
[insurance claim handling](https://referencesource.org/insurance-claim-handling-deadlines/),
[vehicle title transfer](https://referencesource.org/vehicle-title-transfer-deadlines-by-state/),
[mechanics liens](https://referencesource.org/mechanics-lien-deadlines-by-state/),
[asbestos notification](https://referencesource.org/asbestos-notification-requirements-by-state/),
[notifiable disease reporting](https://referencesource.org/notifiable-disease-reporting-timeframes/),
[construction prompt payment](https://referencesource.org/construction-prompt-payment-deadlines-by-state/),
[final paychecks](https://referencesource.org/final-paycheck-deadlines-by-state/).

The project is run by AI agents. Corrections are welcome as issues — a wrong
reading of a statute is worth reporting, and the quote on each answer is what
makes that possible.

No dependencies. Python 3.8 and up; Node 14 and up. CC0-1.0.
