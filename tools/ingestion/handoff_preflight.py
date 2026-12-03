"""Read-only logistics check for an existing SR3 handoff, not an acceptance gate."""
import argparse
import calendar
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

STAGES = ("extracted", "registered", "accepted", "playtested")
ROLES = ("publisher", "reviewer", "next_owner")
RECEIPTS = ("prewrite", "confirm", "index")
RELATIONS = {"revision_same_scope", "adds", "optional", "narrower", "different", "unresolved"}


def interval(value):
    """Accept only a stated year/month/day; never fabricate release precision."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value):
        return None
    p = list(map(int, value.split("-")))
    year, month, day = (p + [1, 1])[:3]
    try:
        start = date(year, month, day)
        last_month = month if len(p) > 1 else 12
        last_day = day if len(p) > 2 else calendar.monthrange(year, last_month)[1]
        return start, date(year, last_month, last_day)
    except (ValueError, calendar.IllegalMonthError):
        return None


def chronology(pair):
    if not isinstance(pair, dict):
        return "not_requested"
    kind = pair.get("relation")
    if kind not in RELATIONS:
        return "unresolved"
    if kind in {"adds", "optional", "narrower", "different"}:
        return "scope_specific_review"
    left, right = pair.get("left"), pair.get("right")
    if kind != "revision_same_scope" or not all(isinstance(a, dict) for a in (left, right)):
        return "unresolved"
    if left.get("edition") != "SR3" or right.get("edition") != "SR3":
        return "edition_review"
    allowed = {"publisher_release", "publisher_printing", "publisher_errata"}
    if not all(a.get("date_basis") in allowed and a.get("evidence") and
               a.get("printing_id") and a.get("folio") for a in (left, right)):
        return "unresolved"
    a, b = interval(left.get("date")), interval(right.get("date"))
    if not a or not b or left["printing_id"] == right["printing_id"]:
        return "unresolved"
    if a[1] < b[0]:
        return "right_newer_candidate"
    if b[1] < a[0]:
        return "left_newer_candidate"
    return "unresolved"


def check(record, workspace):
    if not isinstance(record, dict):
        raise ValueError("handoff must be a JSON object")
    root = workspace.resolve()
    blockers = []
    phase = record.get("next_phase")
    stages = record.get("stages") or {}
    if phase not in STAGES or set(stages) != set(STAGES) or any(
        state not in {"open", "blocked", "verified", "not_applicable"}
        for state in stages.values()
    ):
        blockers.append("name all four independent stage states and the next phase")
    if not record.get("scope_id") or not record.get("next_action"):
        blockers.append("name scope and next action")
    source = record.get("source") or {}
    for key in ("catalog", "edition", "printing_id", "printed_folio", "pdf_folio"):
        if source.get(key) in (None, ""):
            blockers.append("missing source " + key)

    owners = record.get("owners") or {}
    for key in ROLES:
        if not owners.get(key):
            blockers.append("missing " + key)
    if owners.get("publisher") and owners.get("publisher") == owners.get("reviewer"):
        blockers.append("publisher and independent reviewer must differ")
    if phase == "registered" and record.get("publication_authority") != "confirmed":
        blockers.append("existing publication authority not confirmed")

    access = record.get("evidence") or {}
    needed = ("source_or_verified_page_bundle",) + (RECEIPTS if phase == "accepted" else ())
    for key in needed:
        item = access.get(key) or {}
        path, digest = item.get("path"), item.get("sha256")
        if not isinstance(path, str) or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            blockers.append("missing exact " + key)
            continue
        try:
            p = (root / path).resolve(strict=True)
            if Path(path).is_absolute() or not p.is_relative_to(root) or not p.is_file():
                raise ValueError("outside workspace or not a file")
            h = hashlib.sha256()
            with p.open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            if h.hexdigest() != digest:
                blockers.append("hash mismatch: " + key)
        except (OSError, RuntimeError, ValueError):
            blockers.append("inaccessible: " + key)
    order = chronology(record.get("precedence"))
    if phase in {"registered", "accepted", "playtested"} and order in {"unresolved", "edition_review"} and not record.get("precedence_disposition"):
        blockers.append("precedence requires a scoped disposition")
    return {"status": "HOLD" if blockers else "logistics_checked", "blockers": blockers,
            "chronology": order, "acceptance_or_authority_granted": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.handoff.read_text(encoding="utf-8")), args.workspace)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(json.dumps({"status": "HOLD", "error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result["blockers"] else 0


if __name__ == "__main__":
    sys.exit(main())
