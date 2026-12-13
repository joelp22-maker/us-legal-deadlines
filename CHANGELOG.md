# Changelog

## 0.1.2 — 13 December 2026

**Seven more states hold an asbestos-notice rule: Arkansas, the District of
Columbia, Mississippi, New Jersey, New Mexico, Oklahoma and Tennessee.** The
records behind that event grew after 0.1.0 was built and the package was still
shipping the older file, which `ops/packages-vs-records.py` reported. 883 rules
now, over the same 13 events and 52 jurisdictions, of which 580 compute a date
and 303 return the statute's own words. No change to the arithmetic or the
interface.

The same rules can now be asked without installing anything, at
https://huggingface.co/spaces/referencesource/legal-deadline-calculator, which
runs this package's own `index.js` in the reader's browser.

## 0.1.1 — 12 December 2026

No change to the rules or the arithmetic. The README's "Where it comes from"
named seven of the ten tables the rules are read from; it now names all ten.
The 0.1.0 entry below described an earlier draft and is corrected.

## 0.1.0 — 12 December 2026

First release. 876 rules over 13 events and 52 jurisdictions; 573 compute a
date and 303 return the statute's own words instead, because the statute
states no number of days or makes the deadline turn on something it does not
fix, such as the employer's pay cycle. Business-day counts skip weekends and
the eleven US federal holidays as observed.
