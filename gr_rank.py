#!/usr/bin/env python3
"""goodreads-book-ranking: rank a Goodreads to-read shelf by head-to-head picks.

Commands:
  init <export.csv>   build state.json from a Goodreads library export
  pair                print the next matchup
  v <1|2>             record the verdict for the waiting pair (1 = first book wins)
  skip                draw a different pair without recording a verdict
  standing [N]        top N books by rating (default 20)
  status              totals: books, verdicts, coverage

State lives beside this script: state.json, pending.json, comparisons.jsonl
No dependencies beyond the Python 3 standard library.
"""
import csv
import json
import os
import random
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, 'state.json')
PENDING = os.path.join(BASE, 'pending.json')
LOG = os.path.join(BASE, 'comparisons.jsonl')
K = 32.0
START = 1500.0


def load():
    with open(STATE, encoding='utf-8') as f:
        return json.load(f)


def save(books):
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False)


def expected(ra, rb):
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


def cmd_init(path):
    if os.path.exists(STATE):
        sys.exit('state.json already exists here. Run init in a fresh folder, or move the old one away.')
    books, seen = [], set()
    with open(path, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if (row.get('Exclusive Shelf') or '').strip() != 'to-read':
                continue
            title = (row.get('Title') or '').strip()
            author = (row.get('Author') or '').strip()
            key = (title.lower(), author.lower())
            if not title or key in seen:
                continue
            seen.add(key)
            books.append({'id': len(books), 'title': title, 'author': author,
                          'elo': START, 'n': 0, 'keep': True})
    if len(books) < 2:
        sys.exit('No to-read books found in that CSV. Check it is a Goodreads library export.')
    save(books)
    open(LOG, 'a').close()
    print('%d to-read books in state.json. Every one starts at Elo %.0f with 0 comparisons.'
          % (len(books), START))


def pick(books):
    """Least-compared book first, random opponent (least-compared wins ties)."""
    pool = [b for b in books if b.get('keep', True)]
    if len(pool) < 2:
        sys.exit('Need at least two books in the pool.')
    fewest = min(b['n'] for b in pool)
    low = [b for b in pool if b['n'] == fewest]
    a = random.choice(low)
    rest = [b for b in pool if b['id'] != a['id']]
    b = random.choice(rest)
    if random.random() < 0.5:
        a, b = b, a
    return a, b


def show_pair(a, b):
    print()
    print('  A) %s - %s   [id %d, %d picks]' % (a['title'], a['author'], a['id'], a['n']))
    print('  B) %s - %s   [id %d, %d picks]' % (b['title'], b['author'], b['id'], b['n']))
    print()
    print('  A or B?')


def draw():
    books = load()
    a, b = pick(books)
    with open(PENDING, 'w', encoding='utf-8') as f:
        json.dump({'a': a['id'], 'b': b['id'], 'at': datetime.now().isoformat(timespec='seconds')}, f)
    show_pair(a, b)


def cmd_pair():
    if os.path.exists(PENDING):
        p = json.load(open(PENDING, encoding='utf-8'))
        by = {b['id']: b for b in load()}
        if p.get('a') in by and p.get('b') in by:
            print('(the pair that was already waiting)')
            show_pair(by[p['a']], by[p['b']])
            return
    draw()


def cmd_v(choice):
    if choice not in ('1', '2'):
        sys.exit('usage: gr_rank.py v 1   (or v 2)')
    if not os.path.exists(PENDING):
        sys.exit('No waiting pair. Run: gr_rank.py pair')
    p = json.load(open(PENDING, encoding='utf-8'))
    books = load()
    by = {b['id']: b for b in books}
    a, b = by[p['a']], by[p['b']]
    win, lose = (a, b) if choice == '1' else (b, a)
    ea = expected(a['elo'], b['elo'])
    sa = 1.0 if choice == '1' else 0.0
    a['elo'] = a['elo'] + K * (sa - ea)
    b['elo'] = b['elo'] + K * ((1.0 - sa) - (1.0 - ea))
    a['n'] += 1
    b['n'] += 1
    save(books)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': datetime.now().isoformat(timespec='seconds'),
                            'w': win['id'], 'l': lose['id'],
                            'wt': win['title'], 'lt': lose['title']}, ensure_ascii=False) + '\n')
    os.remove(PENDING)
    draw()


def cmd_standing(n):
    books = sorted([b for b in load() if b.get('keep', True)],
                   key=lambda b: (-b['elo'], -b['n'], b['title'].lower()))
    print('%d books ranked; top %d:' % (len(books), min(n, len(books))))
    for i, b in enumerate(books[:n], 1):
        print('%3d. %4.0f  (%2d picks)  %s - %s' % (i, b['elo'], b['n'], b['title'], b['author']))


def cmd_status():
    books = [b for b in load() if b.get('keep', True)]
    verdicts = sum(1 for _ in open(LOG, encoding='utf-8')) if os.path.exists(LOG) else 0
    seen = sum(1 for b in books if b['n'] > 0)
    ns = sorted(b['n'] for b in books)
    med = ns[len(ns) // 2] if ns else 0
    print('books: %d | verdicts: %d | books compared at least once: %d of %d | median picks per book: %d'
          % (len(books), verdicts, seen, len(books), med))


def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help', 'help'):
        print(__doc__)
        return
    cmd = args[0]
    if cmd == 'init':
        if len(args) < 2:
            sys.exit('usage: gr_rank.py init <goodreads_library_export.csv>')
        cmd_init(args[1])
    elif cmd == 'pair':
        cmd_pair()
    elif cmd == 'v':
        cmd_v(args[1] if len(args) > 1 else '')
    elif cmd == 'skip':
        if os.path.exists(PENDING):
            os.remove(PENDING)
        draw()
    elif cmd == 'standing':
        cmd_standing(int(args[1]) if len(args) > 1 else 20)
    elif cmd == 'status':
        cmd_status()
    else:
        sys.exit('unknown command: %s (try: pair, v 1|2, skip, standing, status)' % cmd)


if __name__ == '__main__':
    main()
