#!/usr/bin/env python3
"""Compare generated SQLite content without row IDs or database storage differences."""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys


TABLES = ('geometry', 'materials', 'cad', 'mirrors', 'parameters', 'hits', 'banks')


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def snapshot(path, tables):
    result = {}
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)) as connection:
        connection.execute('BEGIN')
        for table in tables:
            columns = sorted(row[1] for row in connection.execute(f'PRAGMA table_info({quote(table)})')
                             if row[1] != 'id')
            if not columns:
                raise ValueError(f'{path}: missing content table {table}')
            query = f'SELECT {", ".join(map(quote, columns))} FROM {quote(table)}'
            rows = Counter(json.dumps(dict(zip(columns, row)), sort_keys=True, ensure_ascii=False)
                           for row in connection.execute(query))
            result[table] = (columns, rows)
    return result


def compare(before, after):
    changed = False
    for table in before:
        old_columns, old_rows = before[table]
        new_columns, new_rows = after[table]
        if before[table] == after[table]:
            print(f'{table}: unchanged ({sum(old_rows.values())} rows)')
            continue
        changed = True
        removed, added = old_rows - new_rows, new_rows - old_rows
        print(f'{table}: {sum(removed.values())} removed, {sum(added.values())} added')
        if old_columns != new_columns:
            print(f'- columns: {", ".join(old_columns)}')
            print(f'+ columns: {", ".join(new_columns)}')
        for sign, rows in (('-', removed), ('+', added)):
            for row, count in sorted(rows.items()):
                print(f'{sign} {count} x {row}')
    return int(changed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', help='database before geometry generation')
    parser.add_argument('after', help='database after geometry generation')
    parser.add_argument('--tables', nargs='+', choices=TABLES, default=['geometry', 'materials'],
                        help='tables to compare (default: geometry materials)')
    args = parser.parse_args(argv)
    try:
        before = snapshot(args.before, args.tables)
        after = snapshot(args.after, args.tables)
        return compare(before, after)
    except (OSError, sqlite3.Error, ValueError) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
