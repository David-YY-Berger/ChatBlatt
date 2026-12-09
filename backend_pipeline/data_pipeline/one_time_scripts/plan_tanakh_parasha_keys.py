"""Generate a read-only TN key map from an explicit complete key inventory."""

import argparse
import json
import re

from backend.db.data_names.Parashot import parasha_component_for_segment_refs
from backend.models_db.Enums import SourceType
from backend.models_db.SourceClasses.SourceClass import SourceClass


def plan_keys(passages, existing_keys):
    old_keys = [row["key"] for row in passages]
    if len(set(old_keys)) != len(old_keys) or len(set(existing_keys)) != len(existing_keys):
        raise ValueError("Duplicate keys in inventory")
    if any(not key.startswith("TN_") for key in existing_keys):
        raise ValueError("The inventory must contain only TN keys")
    if set(old_keys) != set(existing_keys):
        raise ValueError("Passages and existing key inventory must contain the same TN keys")
    mapping, unresolved = [], []
    for passage in passages:
        key = passage["key"]
        parts = key.split("_")
        if len(parts) != 4 or parts[0] != "TN":
            raise ValueError(f"Invalid TN key: {key!r}")
        refs = passage.get("ref_list")
        try:
            if not isinstance(refs, list) or not refs:
                raise ValueError("No segment references")
            if any(not isinstance(ref, str) or not ref.startswith(parts[1] + " ") for ref in refs):
                raise ValueError("Segment reference does not match key book")
            section = re.fullmatch(r"(\d+):(\d+)(?:[-\u2013\u2014](?:(\d+):)?(\d+))?", parts[3])
            if not section:
                raise ValueError("Section does not specify unambiguous verse endpoints")
            positions = []
            for ref in refs:
                verse = re.fullmatch(re.escape(parts[1]) + r" (\d+):(\d+)", ref)
                if not verse:
                    raise ValueError(f"Invalid verse reference {ref!r}")
                positions.append(tuple(map(int, verse.groups())))
            start_chapter, start_verse, end_chapter, end_verse = section.groups()
            start = (int(start_chapter), int(start_verse))
            end = (int(end_chapter or start_chapter), int(end_verse or start_verse))
            if positions[0] != start or positions[-1] != end or any(
                    left >= right for left, right in zip(positions, positions[1:])):
                raise ValueError("Verse references do not match ordered section endpoints")
            parasha = parasha_component_for_segment_refs(refs)
            new_key = SourceClass.get_key_from_parasha_details(SourceType.TN, parts[1], parasha, parts[3])
        except ValueError as exc:
            unresolved.append({"key": key, "reason": str(exc)})
            continue
        mapping.append({"old": key, "new": new_key})
    targets = [row["new"] for row in mapping]
    if len(set(targets)) != len(targets):
        raise ValueError("Multiple source keys map to the same target")
    old_set = set(old_keys)
    if any(row["new"] in old_set and row["new"] != row["old"] for row in mapping):
        raise ValueError("A target key already exists")
    return {"mapping": mapping, "unresolved": unresolved,
            "changed": sum(row["old"] != row["new"] for row in mapping)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", help="JSON file with passages and existing_keys")
    args = parser.parse_args()
    with open(args.inventory, encoding="utf-8") as file:
        inventory = json.load(file)
    print(json.dumps(plan_keys(inventory["passages"], inventory["existing_keys"]), indent=2))


if __name__ == "__main__":
    main()
