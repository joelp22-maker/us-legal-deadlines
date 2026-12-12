"""Run with: python3 -m pytest tests/ -q   (or: python3 tests/test_deadlines.py)

The cases below are the same ones the npm package is tested on, so the two
halves cannot drift apart. Each expected date was worked out by hand from the
statute quoted in the record.
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import us_legal_deadlines as d  # noqa: E402

CASES = [
    # 14 business days from Mon 4 Jan 2027, skipping MLK Day on 18 Jan
    ("security-deposit-return", "Arizona", "2027-01-04", None, "2027-01-25", "business_days"),
    # 30 calendar days from 1 Mar 2027
    ("data-breach-notice", "Florida", "2027-03-01", None, "2027-03-31", "calendar_days"),
    # six months from 31 Jan 2027, clamped to the end of July
    ("tort-claim-notice", "California", "2027-01-31", "death, personal injury", "2027-07-31", "months"),
    # 10 weekdays BEFORE a 19 Jul 2027 start. Alabama's form says weekdays, and
    # its record says so, which means observed 4 July (Mon 5th) still counts.
    ("asbestos-notice", "Alabama", "2027-07-19", None, "2027-07-05", "weekdays"),
    # 10 business days BEFORE a 19 Jul 2027 start, skipping observed 4 July
    ("asbestos-notice", "Arizona", "2027-07-19", None, "2027-07-02", "business_days"),
    # five business days from Mon 4 Jan 2027
    ("insurance-claim-decision", "Texas", "2027-01-04", "pay accepted", "2027-01-11", "business_days"),
]


def test_every_case_computes_the_date_worked_out_by_hand():
    for event, jur, trigger, variant, expected, unit in CASES:
        r = d.due_date(event, jur, trigger, variant=variant)
        assert r["due"] == expected, "%s/%s: %s != %s" % (event, jur, r["due"], expected)
        assert r["unit"] == unit
        assert r["source_quote"] and len(r["source_quote"]) > 20
        assert r["citation"]


def test_a_date_object_works_as_well_as_a_string():
    a = d.due_date("data-breach-notice", "Florida", "2027-03-01")
    b = d.due_date("data-breach-notice", "Florida", datetime.date(2027, 3, 1))
    assert a["due"] == b["due"] == "2027-03-31"


def test_a_state_code_and_a_second_spelling_of_a_place_both_resolve():
    full = d.due_date("security-deposit-return", "Arizona", "2027-01-04")
    code = d.due_date("security-deposit-return", "AZ", "2027-01-04")
    assert code["due"] == full["due"]
    assert code["jurisdiction"] == "Arizona"
    # the District of Columbia is spelled two ways across the source datasets
    # and must be one jurisdiction here
    a = d.due_date("mechanics-lien-recording", "District of Columbia", "2027-01-04")
    b = d.due_date("mechanics-lien-recording", "Washington D.C.", "2027-01-04")
    c = d.due_date("mechanics-lien-recording", "DC", "2027-01-04")
    assert a["due"] == b["due"] == c["due"]
    assert "Washington D.C." not in d.jurisdictions()


def test_a_deadline_stated_in_words_returns_no_date_and_says_why():
    r = d.due_date("data-breach-notice", "Michigan", "2027-03-01")
    assert r["due"] is None
    assert r["computable"] is False
    assert "words" in r["why_not_computable"]
    assert r["stated"]


def test_a_two_limb_deadline_is_refused_rather_than_half_computed():
    # "within seven working days OR the next regular payday, whichever is
    # sooner": the second limb turns on the employer's pay cycle
    r = d.due_date("final-pay-involuntary", "Arizona", "2027-01-04")
    assert r["due"] is None
    assert "pay cycle" in r["why_not_computable"]
    # only the states that fix a plain number compute at all
    can = [x for x in d.rules("final-pay-involuntary") if x["computable"]]
    assert [x["jurisdiction"] for x in can] == ["Texas"]


def test_an_outer_limit_says_so():
    r = d.due_date("data-breach-notice", "Ohio", "2027-03-01")
    assert r["limit_type"] == "outer_limit"
    assert "outer limit" in r["note"]


def test_a_state_with_several_rules_refuses_to_guess():
    try:
        d.due_date("tort-claim-notice", "California", "2027-01-31")
    except d.AmbiguousRule as e:
        assert len(e.variants) > 1
    else:
        raise AssertionError("California should be ambiguous")


def test_an_exact_variant_name_wins_over_a_longer_one_containing_it():
    for r in d.rules():
        if not r.get("variant"):
            continue
        got = d.due_date(r["event"], r["jurisdiction"], "2027-03-01", variant=r["variant"])
        assert got["variant"] == r["variant"]


def test_an_unknown_event_and_an_unknown_state_each_name_what_is_held():
    try:
        d.due_date("no-such-event", "Ohio", "2027-01-01")
    except d.UnknownEvent as e:
        assert "events held are" in str(e)
    else:
        raise AssertionError("should refuse an unknown event")
    try:
        d.due_date("security-deposit-return", "Narnia", "2027-01-01")
    except d.UnknownJurisdiction:
        pass
    else:
        raise AssertionError("should refuse an unknown jurisdiction")


def test_a_bad_date_is_refused_not_guessed_at():
    for bad in ("1 March 2027", "2027-02-30", "", "2027"):
        try:
            d.due_date("data-breach-notice", "Florida", bad)
        except d.DeadlineError:
            pass
        else:
            raise AssertionError("should refuse %r" % (bad,))


def test_2027_federal_holidays_are_the_eleven_observed():
    h = {k.isoformat(): v for k, v in d.federal_holidays(2027).items()}
    assert len(h) == 11
    assert h["2027-01-18"] == "Birthday of Martin Luther King, Jr."
    assert h["2027-06-18"] == "Juneteenth National Independence Day"  # Sat 19th
    assert h["2027-07-05"] == "Independence Day"  # Sun 4th
    assert h["2027-11-25"] == "Thanksgiving Day"
    assert h["2027-12-24"] == "Christmas Day"  # Sat 25th


def test_a_weekday_count_counts_a_weekday_holiday_where_the_record_says_it_does():
    r = d.due_date("asbestos-notice", "North Carolina", "2027-07-19")
    assert r["unit"] == "weekdays"
    assert r["due"] == "2027-07-05"  # observed Independence Day, still counted
    assert "still counts" in r["note"]
    assert r["holidays_skipped"] == []
    # and the three that say so are the only ones counted this way
    assert len([x for x in d.rules() if x["unit"] == "weekdays"]) == 3


def test_a_business_day_count_never_lands_on_a_weekend_or_holiday():
    h = {k.isoformat() for k in d.federal_holidays(2027)}
    for r in d.rules():
        if not r["computable"] or r["unit"] != "business_days":
            continue
        got = d.due_date(r["event"], r["jurisdiction"], "2027-01-04", variant=r.get("variant"))
        day = datetime.date.fromisoformat(got["due"])
        assert day.weekday() < 5, "%s/%s landed on a weekend" % (r["event"], r["jurisdiction"])
        assert got["due"] not in h


def test_every_computable_rule_answers_and_no_other_returns_a_date():
    computable = words = 0
    for r in d.rules():
        got = d.due_date(r["event"], r["jurisdiction"], "2027-03-01", variant=r.get("variant"))
        if r["computable"]:
            assert got["due"], "%s/%s" % (r["event"], r["jurisdiction"])
            computable += 1
        else:
            assert got["due"] is None
            words += 1
    assert computable >= 570, "only %d computable rules" % computable
    assert words >= 295, "only %d rules kept as words" % words


def test_every_event_is_described_and_holds_jurisdictions():
    evs = d.events()
    assert len(evs) >= 13
    for e in evs:
        assert e["what"] and len(e["what"]) > 10
        assert e["direction"] in ("after", "before")
        assert d.jurisdictions(e["event"])


if __name__ == "__main__":
    passed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok %s" % name)
            passed += 1
    print("\n%d checks passed" % passed)
