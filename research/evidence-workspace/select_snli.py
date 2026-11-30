"""Reproduce the preregistered SNLI sample from the pinned local Parquet file."""
from hashlib import sha256
import json
from pathlib import Path

import duckdb

DATASET_SHA="4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c"
SEED="theseus-snli-v1:"


def select_rows(rows,per_class=10):
    if type(per_class) is not int or not 1<=per_class<=10:
        raise ValueError("sample bound")
    selected=[]
    for label in (0,1,2):
        ranked=sorted((r for r in rows if r[3]==label),
                      key=lambda r:(sha256((SEED+str(r[0])).encode()).hexdigest(),r[0]))
        if len(ranked)<per_class:
            raise ValueError("insufficient label coverage")
        selected.extend(ranked[:per_class])
    return selected


def main():
    source=Path("snli-test.parquet").resolve()
    if source.stat().st_size>8*1024*1024 or sha256(source.read_bytes()).hexdigest()!=DATASET_SHA:
        raise ValueError("pinned dataset identity")
    with duckdb.connect() as db:
        rows=db.execute("SELECT file_row_number,premise,hypothesis,label FROM read_parquet(?,file_row_number=true)",
                        [str(source)]).fetchall()
        # Independently express the same deterministic selection in SQL.
        sql=db.execute("""
            WITH ranked AS (
              SELECT file_row_number,premise,hypothesis,label,
                row_number() OVER (PARTITION BY label ORDER BY
                  sha256('theseus-snli-v1:' || file_row_number::VARCHAR),file_row_number) AS pos
              FROM read_parquet(?,file_row_number=true) WHERE label IN (0,1,2))
            SELECT file_row_number,premise,hypothesis,label FROM ranked
            WHERE pos<=10 ORDER BY label,pos
        """,[str(source)]).fetchall()
    if len(rows)!=10000 or len({r[0] for r in rows})!=10000 or sql!=select_rows(rows):
        raise ValueError("selection parity")
    print(json.dumps([dict(row=i,premise=p,hypothesis=h,label=l) for i,p,h,l in sql],
                     ensure_ascii=False,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
