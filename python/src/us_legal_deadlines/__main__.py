"""us-legal-deadlines on the command line.

    us-legal-deadlines security-deposit-return Arizona 2027-01-04
    us-legal-deadlines --events
    us-legal-deadlines --states tort-claim-notice
"""
import json as _json
import sys

from . import (AmbiguousRule, DeadlineError, due_date, events, jurisdictions)

USAGE = """us-legal-deadlines — a state, an event and a date in, the due date out

  us-legal-deadlines <event> <state> <YYYY-MM-DD> [variant]
  us-legal-deadlines --events            every event, with what is due
  us-legal-deadlines --states <event>    the states held for one event
  --json                                 print the whole answer as JSON

Example:
  us-legal-deadlines security-deposit-return Arizona 2027-01-04
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]

    if not argv or argv[0] in ("-h", "--help"):
        sys.stdout.write(USAGE)
        return 0
    if argv[0] == "--events":
        for e in events():
            sys.stdout.write(
                "%s\n    %s\n    counted %s %s; %d jurisdictions\n"
                % (e["event"], e["what"], e["direction"], e["trigger"],
                   len(jurisdictions(e["event"]))))
        return 0
    if argv[0] == "--states":
        if len(argv) < 2:
            sys.stderr.write("--states needs an event\n")
            return 2
        sys.stdout.write("\n".join(jurisdictions(argv[1])) + "\n")
        return 0

    if len(argv) < 3:
        sys.stdout.write(USAGE)
        return 2
    event, state, date = argv[0], argv[1], argv[2]
    variant = argv[3] if len(argv) > 3 else None
    r = due_date(event, state, date, variant=variant)

    if as_json:
        sys.stdout.write(_json.dumps(r, indent=2) + "\n")
        return 0 if r["due"] else 1
    if not r["due"]:
        sys.stdout.write(
            'No date can be computed. %s.\n%s states: "%s"\n%s\n%s\n'
            % (r["why_not_computable"], r["jurisdiction"], r["stated"],
               r.get("citation") or "", r.get("record_url") or ""))
        return 1
    edge = " (outer limit — see the note)" if r["limit_type"] == "outer_limit" else ""
    out = ["%s%s" % (r["due"], edge),
           "%d %s %s %s (%s)" % (r["count"], r["unit"].replace("_", " "),
                                 r["direction"], r["trigger_date"],
                                 r["clock_starts"])]
    if r["holidays_skipped"]:
        out.append("holidays skipped: %s" % ", ".join(r["holidays_skipped"]))
    if r["note"]:
        out.append("note: %s" % r["note"])
    out.append(r.get("citation") or "")
    out.append('"%s"' % r["stated"])
    out.append(r.get("record_url") or "")
    sys.stdout.write("\n".join(out) + "\n")
    return 0


def cli():
    try:
        sys.exit(main())
    except AmbiguousRule as err:
        sys.stderr.write("%s\n" % err)
        sys.exit(2)
    except DeadlineError as err:
        sys.stderr.write("%s\n" % err)
        sys.exit(2)


if __name__ == "__main__":
    cli()
