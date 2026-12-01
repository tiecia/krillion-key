# Krillion CLI

Show the least-picked answers listed for today's Krillion prompts. Requires Python 3.8+ and an internet connection. No dependencies, login, or setup.

```sh
python3 krillion.py           # one answer per prompt
python3 krillion.py --top 5   # five rare answers per prompt
python3 krillion.py --help
```

The CLI reads the puzzle date and prompts from `/api/today`, then fetches `/api/answer-popularity` for that date.[1][2] This follows Krillion's puzzle date rather than your computer's local date.

Krillion rewards rarer answers.[3] The CLI sorts by ascending reported pick count, breaking ties alphabetically (case-insensitive). Counts are a snapshot and do not guarantee acceptance or an exact in-game score. A prompt with no reported picks is labeled as such.

Run the tests with `python3 -m unittest -v`.

## Sources

[1] https://krillion.io/api/today
[2] https://krillion.io/api/answer-popularity?date=2026-12-01
[3] https://krillion.io
