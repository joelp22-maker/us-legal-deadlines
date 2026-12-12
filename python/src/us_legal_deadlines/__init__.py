"""US legal deadlines: a state, an event and a date in, the due date out.

Every answer carries the statute citation and the sentence the deadline was
read from. Where a statute states the deadline in words rather than a number
of days ("without unreasonable delay"), no date is returned and the words are
given instead.

    >>> from us_legal_deadlines import due_date
    >>> r = due_date("security-deposit-return", "Arizona", "2027-01-04")
    >>> r["due"]
    '2027-01-25'
    >>> r["citation"]
    'Ariz. Rev. Stat. § 33-1321(D)'

This is published data and arithmetic, not legal advice. A statute can toll,
extend or change how a period is counted in ways no record of its text shows.
"""
import datetime as _dt
import json as _json
import os as _os

__version__ = "0.1.0"
__all__ = ["due_date", "events", "rules", "jurisdictions", "federal_holidays",
           "DeadlineError", "UnknownEvent", "UnknownJurisdiction",
           "AmbiguousRule"]

_HERE = _os.path.dirname(_os.path.abspath(__file__))
with open(_os.path.join(_HERE, "deadlines.json")) as _fh:
    _DATA = _json.load(_fh)

_EVENTS = _DATA["events"]
_RULES = _DATA["rules"]
# "AZ" for Arizona, and "Washington D.C." for the District of Columbia, which
# two of the source datasets spell differently
_ALIASES = _DATA.get("aliases", {})


class DeadlineError(Exception):
    """Base class for every error this package raises."""


class UnknownEvent(DeadlineError):
    pass


class UnknownJurisdiction(DeadlineError):
    pass


class AmbiguousRule(DeadlineError):
    """More than one rule matches; pass variant= to say which."""

    def __init__(self, message, variants):
        super().__init__(message)
        self.variants = variants


# ---------------------------------------------------------------- holidays

def _nth_weekday(year, month, weekday, n):
    d = _dt.date(year, month, 1)
    d += _dt.timedelta(days=(weekday - d.weekday()) % 7)
    return d + _dt.timedelta(days=7 * (n - 1))


def _last_weekday(year, month, weekday):
    d = _dt.date(year, month, 31 if month == 12 else 1)
    if month != 12:
        nxt = _dt.date(year + (month == 12), month % 12 + 1, 1)
        d = nxt - _dt.timedelta(days=1)
    return d - _dt.timedelta(days=(d.weekday() - weekday) % 7)


def federal_holidays(year):
    """The eleven US federal holidays for a year, as observed.

    5 U.S.C. 6103. A holiday falling on a Saturday is observed on the Friday
    before and one falling on a Sunday on the Monday after, which is how the
    Office of Personnel Management states it. State and local holidays are not
    in this list, and a statute may count a different set.
    """
    fixed = [
        (1, 1, "New Year's Day"),
        (6, 19, "Juneteenth National Independence Day"),
        (7, 4, "Independence Day"),
        (11, 11, "Veterans Day"),
        (12, 25, "Christmas Day"),
    ]
    out = {}
    for month, day, name in fixed:
        d = _dt.date(year, month, day)
        if d.weekday() == 5:
            d -= _dt.timedelta(days=1)
        elif d.weekday() == 6:
            d += _dt.timedelta(days=1)
        out[d] = name
    out[_nth_weekday(year, 1, 0, 3)] = "Birthday of Martin Luther King, Jr."
    out[_nth_weekday(year, 2, 0, 3)] = "Washington's Birthday"
    out[_last_weekday(year, 5, 0)] = "Memorial Day"
    out[_nth_weekday(year, 9, 0, 1)] = "Labor Day"
    out[_nth_weekday(year, 10, 0, 2)] = "Columbus Day"
    out[_nth_weekday(year, 11, 3, 4)] = "Thanksgiving Day"
    return dict(sorted(out.items()))


def _is_business_day(d, cache):
    if d.weekday() >= 5:
        return False
    if d.year not in cache:
        cache[d.year] = federal_holidays(d.year)
    return d not in cache[d.year]


# ---------------------------------------------------------------- arithmetic

def _add_months(d, months):
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, _days_in_month(year, month))
    return _dt.date(year, month, day)


def _days_in_month(year, month):
    if month == 12:
        return 31
    return (_dt.date(year + (month == 12), month % 12 + 1, 1)
            - _dt.timedelta(days=1)).day


def _parse_date(value):
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    try:
        return _dt.datetime.strptime(str(value).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        raise DeadlineError(
            "date must be YYYY-MM-DD or a date object, not %r" % (value,))


def _count_from(start, count, unit, direction):
    """Return (date, holidays skipped). Day one is the day after the trigger."""
    step = 1 if direction == "after" else -1
    skipped = []
    if unit == "calendar_days":
        return start + _dt.timedelta(days=step * count), skipped
    if unit == "months":
        return _add_months(start, step * count), skipped
    if unit == "years":
        return _add_months(start, step * count * 12), skipped
    if unit == "weekdays":
        # Monday to Friday; a public holiday falling on a weekday still counts,
        # which is what the three records using this unit say in so many words
        d = start
        left = count
        while left > 0:
            d += _dt.timedelta(days=step)
            if d.weekday() < 5:
                left -= 1
        return d, skipped
    if unit == "business_days":
        cache = {}
        d = start
        left = count
        while left > 0:
            d += _dt.timedelta(days=step)
            if _is_business_day(d, cache):
                left -= 1
            elif d.weekday() < 5:
                skipped.append(d.isoformat())
        return d, skipped
    raise DeadlineError("unknown unit %r" % (unit,))


# ---------------------------------------------------------------- lookup

def events():
    """Every event this package can answer about, with what each one is."""
    return [dict(v) for v in _EVENTS.values()]


def jurisdictions(event=None):
    """The jurisdictions held, for one event or for all of them."""
    if event is not None and event not in _EVENTS:
        raise UnknownEvent(_unknown_event(event))
    return sorted({r["jurisdiction"] for r in _RULES
                   if event is None or r["event"] == event})


def rules(event=None, jurisdiction=None):
    """Every rule held, filtered by event and jurisdiction."""
    if event is not None and event not in _EVENTS:
        raise UnknownEvent(_unknown_event(event))
    want = _slug(jurisdiction) if jurisdiction else None
    return [dict(r) for r in _RULES
            if (event is None or r["event"] == event)
            and (want is None or r["jurisdiction_id"] == want)]


def _slug(name):
    out = []
    for ch in str(name).lower():
        out.append(ch if ch.isalnum() else "-")
    key = "-".join(p for p in "".join(out).split("-") if p)
    return _ALIASES.get(key, key)


def _unknown_event(event):
    return ("no rules are held for event %r; the events held are %s"
            % (event, ", ".join(sorted(_EVENTS))))


def due_date(event, jurisdiction, trigger_date, variant=None):
    """When something is due, given the date that started the clock.

    event        one of events(), e.g. "security-deposit-return"
    jurisdiction a state or district name, e.g. "Arizona" or "arizona"
    trigger_date the date the clock starts, "YYYY-MM-DD" or a date object.
                 For an event whose direction is "before", this is the date
                 the work is planned to start and the answer is the last day
                 notice may be given.
    variant      which of a jurisdiction's several rules is meant, where it
                 has more than one. Matched on any part of the variant name.

    Returns a dict. "due" holds the date as YYYY-MM-DD, or None where the
    statute states no number of days, in which case "why_not_computable" says
    so and "stated" gives the statute's own words.
    """
    if event not in _EVENTS:
        raise UnknownEvent(_unknown_event(event))
    want = _slug(jurisdiction)
    found = [r for r in _RULES
             if r["event"] == event and r["jurisdiction_id"] == want]
    if not found:
        raise UnknownJurisdiction(
            "no %s rule is held for %r; %d jurisdictions are held for that "
            "event" % (event, jurisdiction, len(jurisdictions(event))))
    if variant is not None:
        needle = str(variant).lower()
        # an exact variant name wins, so a name that is also the start of a
        # longer one is not ambiguous
        narrowed = [r for r in found if (r.get("variant") or "").lower() == needle]
        if not narrowed:
            narrowed = [r for r in found
                        if needle in (r.get("variant") or "").lower()]
        if not narrowed:
            raise AmbiguousRule(
                "no %s rule for %s matches variant %r; the variants held are "
                "%s" % (event, jurisdiction, variant,
                        "; ".join(sorted(r.get("variant") or "(unnamed)"
                                         for r in found))),
                [r.get("variant") for r in found])
        found = narrowed
    if len(found) > 1:
        raise AmbiguousRule(
            "%s holds %d %s rules; pass variant= to say which: %s"
            % (jurisdiction, len(found), event,
               "; ".join(sorted(r.get("variant") or "(unnamed)" for r in found))),
            [r.get("variant") for r in found])

    rule = found[0]
    spec = _EVENTS[event]
    start = _parse_date(trigger_date)
    answer = {
        "event": event,
        "event_is": spec["what"],
        "jurisdiction": rule["jurisdiction"],
        "variant": rule.get("variant"),
        "trigger_date": start.isoformat(),
        "clock_starts": rule.get("trigger"),
        "direction": rule["direction"],
        "computable": rule["computable"],
        "due": None,
        "count": rule["count"],
        "unit": rule["unit"],
        "limit_type": rule["limit_type"],
        "stated": rule["stated"],
        "citation": rule.get("citation"),
        "source": rule.get("source"),
        "source_quote": rule.get("source_quote"),
        "record_url": rule.get("record_url"),
        "note": rule.get("note"),
        "why_not_computable": rule.get("why_not_computable"),
        "holidays_skipped": [],
    }
    if not rule["computable"]:
        return answer
    due, skipped = _count_from(start, rule["count"], rule["unit"],
                               rule["direction"])
    answer["due"] = due.isoformat()
    answer["holidays_skipped"] = skipped
    answer["days_from_trigger"] = (due - start).days
    if rule["limit_type"] == "outer_limit":
        answer["note"] = ((answer["note"] + " ") if answer["note"] else "") + (
            "This is the outer limit. The statute also requires the notice to "
            "be given sooner where it can be, in the words quoted.")
    return answer
