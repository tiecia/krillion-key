#!/usr/bin/env python3
"""Show today's Krillion answers, ranked by observed rarity."""

import argparse
import json
import sys
from datetime import date
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://krillion.io/api"


def fetch_json(url):
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)
    if not isinstance(data, dict):
        raise ValueError("Krillion returned an unexpected response")
    return data


def single_line(text):
    """Replace nonprintable characters, including line breaks, with spaces."""
    return "".join(c if c.isprintable() else " " for c in text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", type=int, default=1, metavar="N",
                        help="show N answers per prompt (default: 1)")
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be at least 1")

    try:
        today = fetch_json(f"{API}/today")
        puzzle_date = today.get("date")
        if not isinstance(puzzle_date, str) or date.fromisoformat(puzzle_date).isoformat() != puzzle_date:
            raise ValueError("the current puzzle has no valid date")
        query = urlencode({"date": puzzle_date})
        popularity = fetch_json(f"{API}/answer-popularity?{query}")
        if popularity.get("date") != puzzle_date:
            raise ValueError("puzzle and popularity dates differ; try again")
        prompts, counts = today.get("prompts"), popularity.get("prompts")
        if not isinstance(prompts, list) or not prompts or not isinstance(counts, dict):
            raise ValueError("Krillion returned unexpected prompt data")
        lines = [f"Krillion {puzzle_date} — rarest by reported pick count"]
        if isinstance(popularity.get("asOf"), str):
            lines.append(f"Counts as of {single_line(popularity['asOf'])}")
        for number, prompt in enumerate(prompts, 1):
            if (not isinstance(prompt, dict) or not isinstance(prompt.get("id"), str)
                    or not isinstance(prompt.get("text"), str)):
                raise ValueError("Krillion returned an invalid prompt")
            answers = counts.get(prompt["id"], {})
            if not isinstance(answers, dict) or any(type(n) is not int or n < 0 for n in answers.values()):
                raise ValueError(f"Krillion returned invalid counts for {prompt['id']}")
            lines.append(f"\n{number}. {single_line(prompt['text'])}")
            if not answers:
                lines.append("   No popularity data yet.")
                continue
            ranked = sorted(answers, key=lambda text: (answers[text], text.casefold(), text))
            for answer in ranked[:args.top]:
                count = answers[answer]
                unit = "pick" if count == 1 else "picks"
                lines.append(f"   {single_line(answer)} ({count:,} {unit})")
    except (HTTPException, OSError, ValueError) as error:
        print(f"krillion: {single_line(str(error))}", file=sys.stderr)
        return 1

    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
