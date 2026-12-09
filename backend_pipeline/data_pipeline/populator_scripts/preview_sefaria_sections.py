"""Preview explicitly specified sections; this command never connects to MongoDB."""

import argparse
import json

from backend_pipeline.data_pipeline.data_fetchers.SefariaVersionedSections import SefariaVersionedSections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", action="append", required=True,
                        help="Bottom-level section reference; repeat for additional sections")
    parser.add_argument("--hebrew-version", required=True)
    parser.add_argument("--english-version", required=True)
    parser.add_argument("--kehati", action="store_true", help="Fetch Hebrew Kehati for Mishnah segments")
    parser.add_argument("--kehati-version", default="Kehati Commentary; Jerusalem, 2016")
    args = parser.parse_args()

    fetcher = SefariaVersionedSections()
    sections = []
    for ref in args.ref:
        section = fetcher.fetch_section(ref, args.hebrew_version, args.english_version)
        if args.kehati:
            section["kehati"] = [
                fetcher.fetch_kehati(segment["ref"], args.kehati_version)
                for segment in section["segments"]
            ]
        sections.append(section)
    print(json.dumps({"sections": sections}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
