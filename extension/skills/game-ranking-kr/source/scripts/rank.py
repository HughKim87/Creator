"""Rank one comparable cohort. Reads a local JSON file and prints JSON."""
import json
import math
import sys
from pathlib import Path


def metric(row, key, positive=False):
    x = row.get(key)
    if type(x) not in (int, float) or not math.isfinite(x) or x < 0 or (positive and x == 0):
        raise ValueError(key)
    return x


def rank(rows):
    valid, missing, names = {}, [], set()
    cohort = None
    for r in rows:
        name = r['game'].strip()
        if not name or name.casefold() in names:
            raise ValueError('Missing or duplicate game')
        names.add(name.casefold())
        group = tuple(r.get(k) for k in ('period', 'snapshot', 'window', 'anchor'))
        if not all(isinstance(v, str) and v.strip() for v in group):
            raise ValueError('Missing comparison context')
        if cohort is not None and group != cohort:
            raise ValueError('Do not combine different periods, snapshots or anchors')
        cohort = group
        try:
            anchor = metric(r,'anchor_mean',True)
            if any(metric(r,k) > 100 for k in ('mean','anchor_mean','first','last')):
                raise ValueError('Trends range')
            valid[name] = (metric(r,'peak'), metric(r,'mean') / anchor,
                           (metric(r,'last') - metric(r,'first')) / anchor,
                           metric(r,'viewers') / metric(r,'channels',True))
        except ValueError as error:
            missing.append(dict(game=name, missing=str(error)))
    out = []
    n = len(valid)
    if n >= 2:
        for name, values in valid.items():
            points = []
            for i, x in enumerate(values):
                lower = sum(v[i] < x for v in valid.values())
                tied = sum(v[i] == x for v in valid.values())
                points.append(100 * (lower + (tied - 1) / 2) / (n - 1))
            score = sum(w * x for w, x in zip((40,30,15,15), points)) / 100
            out.append(dict(game=name, points=[round(x,2) for x in points], score=round(score,2)))
        out.sort(key=lambda r: (-r['score'],r['game']))
        for i, row in enumerate(out):
            row['rank'] = out[i-1]['rank'] if i and out[i-1]['score']==row['score'] else i+1
    return dict(context=cohort, eligible=n, ranked=out, incomplete=missing)


if __name__ == '__main__':
    print(json.dumps(rank(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))), indent=2))
