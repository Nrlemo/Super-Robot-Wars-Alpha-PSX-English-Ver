#!/usr/bin/env python3
"""Falla si una fila traducida de traduccion/lotes/{script,snmsg} difiere de work/dump (lo que compila el build).

Uso: check_lotes.py            (sale con 1 y lista las filas; ignora diferencias de espacios y saltos de línea)
"""
import glob, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
KEYS = {'script': ('script', 'inst'), 'snmsg': ('id',)}


def diferencias():
    out = []
    for kind, key in KEYS.items():
        with open(ROOT / f'work/dump/{kind}.jsonl', encoding='utf-8') as fh:
            dump = {tuple(r[k] for k in key): r.get('en', '') for r in map(json.loads, fh)}
        for f in sorted(glob.glob(str(ROOT / f'traduccion/lotes/{kind}/*.jsonl'))):
            with open(f, encoding='utf-8') as fh:
                for n, r in enumerate(map(json.loads, fh), 1):
                    k = tuple(r[x] for x in key)
                    if r.get('en') and r['en'].split() != dump.get(k, '').split():
                        out.append((f, n, k, r['en'], dump.get(k, '')))
    return out


if __name__ == '__main__':
    d = diferencias()
    for f, n, k, lote, dump in d:
        print(f'{Path(f).relative_to(ROOT)}:{n} {k}\n  lote: {lote!r}\n  dump: {dump!r}')
    print(f'{len(d)} filas distintas entre lotes y dump')
    sys.exit(1 if d else 0)
