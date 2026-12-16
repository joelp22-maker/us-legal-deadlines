# Changelog

## 0.1.3 — 16 December 2026

**Ten mechanics-lien rows now quote the sentence that states their deadline.**
Alaska, Arizona, Colorado, Indiana and Iowa — each for both the prime-contractor
and the subcontractor recording event — carried a quote about *preliminary
notice* instead of about recording the lien. The periods themselves (120 days,
120 days, 4 months, 90 days, 90 days) were right and are unchanged; what was
wrong was the evidence printed beside them, so a reader checking the citation
read a sentence that did not state the number. The records were corrected on the
site and this release picks that up.

Still 883 rules over 13 events and 52 jurisdictions. No change to the arithmetic
or the interface.

`__version__` in the Python module said `0.1.1` while the package itself was
0.1.2; it is now in step with the rest.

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
