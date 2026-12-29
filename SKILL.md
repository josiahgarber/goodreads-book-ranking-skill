---
name: goodreads-book-ranking
description: "Rank a Goodreads to-read shelf by head-to-head picks (Elo)."
---

# Goodreads Book Ranking

Ranks a reader's Goodreads to-read shelf by their own taste. Two books at a time: "which would you rather read next?" Their picks are recorded, Elo turns them into an order, and the order sharpens as the picks pile up.

## When to use

The reader asks to rank, sort or tournament their Goodreads want-to-read shelf, or asks "which of these should I read next" of a big shelf.

## What you need

- A Goodreads library export (CSV): Goodreads -> My Books -> Import and export -> Export library. The script keeps the rows whose `Exclusive Shelf` is `to-read`.
- Python 3. Nothing else; no packages.

## Files

- `gr_rank.py` - the engine: `init`, `pair`, `v`, `skip`, `standing`, `status`
- `state.json` - the books: id, title, author, elo, n (picks so far), keep
- `comparisons.jsonl` - append-only verdict log; the ground truth. Never delete it.
- `pending.json` - the pair currently on the table

## First run

```
python3 gr_rank.py init goodreads_library_export.csv
python3 gr_rank.py pair
```

## A session

1. Run `pair`. It draws the least-compared book and a random opponent. If a pair is already waiting in `pending.json`, `pair` reprints that pair instead of drawing a new one.
2. Show both books to the reader: title, author, and a 1-2 sentence description of each. If you do not know a book, say so or look the blurb up.
3. Wait for "A" or "B" (mapping to 1 or 2). Run `v 1` or `v 2`. It records the verdict and draws the next pair.
4. `skip` draws a different pair without a verdict (duplicates, a bad row).
5. `standing` prints the current top 20. `status` prints coverage: verdicts, books compared at least once, median picks per book.

## Rules that make the list trustworthy

- Every book in the pool gets picked. No seeding, no shortlist, no gut-score ranking up front: every book enters even.
- No scores on the pair cards. Seeing "1720 vs 1500" changes the pick.
- No confirmation line before the next pair ("X beats Y"): it nudges the next pick. The next pair alone.
- One pair at a time, never a grid of books to rank at once.
- Give a description on every appearance, rematches included. A title alone is a coin flip.
- Matchmaking: the least-compared book goes out first, the opponent is random. Once every book has a few picks, send the least-confident book against an opponent of similar rating (nearest rating within ~50 points) to sharpen the order where it matters.
- "Both are great" still counts. Record the pick.
- Never edit or prune `comparisons.jsonl`. If `state.json` is ever in doubt, replay the log.

## How the rating works

Elo, K = 32, every book starts at 1500. Expected score E = 1 / (1 + 10^((R_opponent - R_self) / 400)). The winner gains K * (1 - E) and the loser loses the same amount; `n` counts picks per book. Elo is easy to follow and good enough to steer matchmaking. For a sharper final order, fit a Bradley-Terry model on `comparisons.jsonl` (a posterior on a ratings grid, with uncertainty per book); the order is the deliverable, the numbers are a means to it.

## Optional extras

- Offline arena: a single-file HTML with the pair as cards (covers, blurbs), A/B keys, and an export button that writes a verdicts JSON; a merge step folds the export into the log. Keep the same rules: score-blind cards, one pair at a time, table hidden while picking.
- Shelf sync: after `standing`, reorder the Goodreads to-read shelf to match, by hand or with browser automation. That needs the reader's Goodreads session, so it is a separate step, not part of ranking.
- More books: to add arrivals, re-export and merge new rows into state.json keeping existing elo and n, or start a fresh folder for a new shelf.
