"""Check a local inventory CSV for missing migration-planning evidence."""
import argparse
import csv
import sys

REQUIRED = ("flow", "owner", "route", "baseline_recorded",
            "dependencies_reviewed", "refresh_plan", "continuity_plan")

def check(path):
    with open(path, encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source, strict=True)
        if tuple(rows.fieldnames or ()) != REQUIRED:
            return 2, ["Invalid header: use inventory-template.csv."]
        issues, count, seen = [], 0, set()
        for raw in rows:
            row_number = rows.line_num
            if None in raw or any(value is None for value in raw.values()):
                return 2, [f"Line {row_number}: wrong number of fields."]
            count += 1
            values = {key: value.strip() for key, value in raw.items()}
            flow = values["flow"].casefold()
            reasons = []
            if not flow or not values["owner"]:
                reasons.append("flow and owner are required")
            if flow and flow in seen:
                reasons.append("duplicate flow label; use a unique label")
            seen.add(flow)
            if values["route"].casefold() not in {"copy-first", "in-place"}:
                reasons.append("choose copy-first or in-place")
            if values["baseline_recorded"].casefold() != "yes":
                reasons.append("record a baseline")
            if values["dependencies_reviewed"].casefold() != "yes":
                reasons.append("review downstream dependencies")
            if values["refresh_plan"].casefold() != "confirmed":
                reasons.append("confirm the first-refresh plan")
            if not values["continuity_plan"]:
                reasons.append("document the continuity plan")
            if reasons:
                issues.append(f"Line {row_number}: " + "; ".join(reasons))
        if not count:
            return 2, ["Inventory has no entries."]
        if issues:
            return 1, issues
        return 0, [f"Passed local evidence checks for {count} flow(s)."]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", help="path to inventory CSV")
    args = parser.parse_args()
    try:
        exit_code, messages = check(args.inventory)
    except (OSError, UnicodeError, csv.Error) as error:
        print(f"Could not read inventory: {error}", file=sys.stderr)
        return 2
    print("\n".join(messages))
    return exit_code

if __name__ == "__main__":
    sys.exit(main())
