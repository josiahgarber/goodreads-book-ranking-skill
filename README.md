# goodreads-book-ranking-skill

An agent skill that ranks your Goodreads want-to-read shelf by your own taste. Two books at a time: "A or B?" Your picks feed an Elo rating, and the shelf sorts itself.

- `SKILL.md` - the skill, written for an AI agent in the common SKILL.md format (Claude Code, Codex, Hermes Agent, and others). Copy the folder into your agent's skills folder, or paste the body of SKILL.md into the chat.
- `gr_rank.py` - a small Python script (standard library only) that keeps the books and the ratings: `init`, `pair`, `v`, `skip`, `standing`, `status`.

## Quick start

1. In Goodreads: My Books -> Import and export -> Export library. Save the CSV.
2. In a folder with `gr_rank.py`:

```
python3 gr_rank.py init goodreads_library_export.csv
python3 gr_rank.py pair
```

3. Give the folder (or `SKILL.md`) to your agent and say "rank my Goodreads shelf".

## How it works

Each book starts at Elo 1500. A pick moves the winner up and the loser down; the least-compared book is always the next one out, so every book in the shelf gets a fair number of picks. `standing` prints the order. `comparisons.jsonl` keeps every pick ever made.

## Licence

MIT. See LICENSE.
