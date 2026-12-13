"""Classify normalized event candidates without accessing any calendar."""
import datetime
import json
import sys
import unicodedata
from pathlib import Path


def norm(value):
    if not isinstance(value, str):
        return ''
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def key(row):
    game, kind, platform, edition = (norm(row.get(k)) for k in ('game','kind','platform','edition'))
    if not game or kind not in ('release','update') or platform not in ('pc','mobile'):
        return None
    if kind == 'update' and not edition:
        return None
    try:
        date = datetime.date.fromisoformat(row['date']).isoformat()
    except (TypeError, KeyError, ValueError):
        return None
    return game, kind, platform, edition, date


def compare(data):
    old = [(norm(r.get('game')),key(r)) for r in data['existing']]
    new = [key(r) for r in data['candidates']]
    seen = set()
    for i, item in enumerate(new):
        if item is None:
            result = 'review'
        elif data.get('lookup_complete') is not True:
            result = 'unchecked'
        elif item in seen:
            result = 'repeated_input'
        elif any(other and other[:-1] == item[:-1] and other != item for other in new):
            result = 'conflicting_dates'
        elif any(name == item[0] and other is None for name, other in old):
            result = 'review'
        elif any(other and other[:-1] == item[:-1] and other != item for _, other in old):
            result = 'date_review'
        elif any(other == item for _, other in old):
            result = 'existing'
        else:
            result = 'candidate'
        seen.add(item)
        yield dict(index=i, status=result)


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    print(json.dumps(list(compare(data)), indent=2))

