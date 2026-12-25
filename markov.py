from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
CORPUS_PATH = BASE_DIR / "processed" / "corpus.txt"
DB_PATH = BASE_DIR / "markov.db"

MAX_ORDER = 13
BATCH_SIZE = 100_000
ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя .,!?"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def iter_blocks(block_size=2_000_000):
    allowed = set(ALPHABET)
    tail = ""
    prev_space = False

    with CORPUS_PATH.open("r", encoding="utf-8", errors="ignore") as f:
        while True:
            chunk = f.read(block_size)
            if not chunk:
                break

            buf = []
            for ch in (tail + chunk).lower():
                if ch in allowed:
                    if ch == " ":
                        if not prev_space:
                            buf.append(" ")
                            prev_space = True
                    else:
                        buf.append(ch)
                        prev_space = False
                elif not prev_space:
                    buf.append(" ")
                    prev_space = True

            text = "".join(buf)
            if len(text) > MAX_ORDER:
                yield text[:-MAX_ORDER]
                tail = text[-MAX_ORDER:]
            else:
                tail = text

    if tail.strip():
        yield tail
def create_table(conn, order):
    table = f"markov_{order}"
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(f"""
        CREATE TABLE {table} (
            context TEXT NOT NULL,
            symbol TEXT NOT NULL,
            count INTEGER NOT NULL,
            probability REAL,
            PRIMARY KEY (context, symbol)
        )
    """)
    conn.commit()


def count_order(conn, order):
    table = f"markov_{order}"
    sql = f"""
        INSERT INTO {table} (context, symbol, count)
        VALUES (?, ?, ?)
        ON CONFLICT (context, symbol)
        DO UPDATE SET count = count + excluded.count
    """

    batch = Counter()
    for text in iter_blocks():
        limit = len(text) - order
        for i in range(max(0, limit)):
            if order == 0:
                ctx, sym = "", text[i]
            else:
                ctx, sym = text[i:i + order], text[i + order]
            batch[(ctx, sym)] += 1

            if len(batch) >= BATCH_SIZE:
                conn.executemany(sql, [(k, v, c) for (k, v), c in batch.items()])
                conn.commit()
                batch.clear()

    if batch:
        conn.executemany(sql, [(k, v, c) for (k, v), c in batch.items()])
        conn.commit()

from collections import Counter
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
CORPUS_PATH = BASE_DIR / "processed" / "corpus.txt"
DB_PATH = BASE_DIR / "markov.db"

MAX_ORDER = 13
BATCH_SIZE = 100_000
ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя .,!?"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def iter_blocks(block_size=2_000_000):
    allowed = set(ALPHABET)
    tail = ""
    prev_space = False

    with CORPUS_PATH.open("r", encoding="utf-8", errors="ignore") as f:
        while True:
            chunk = f.read(block_size)
            if not chunk:
                break

            buf = []
            for ch in (tail + chunk).lower():
                if ch in allowed:
                    if ch == " ":
                        if not prev_space:
                            buf.append(" ")
                            prev_space = True
                    else:
                        buf.append(ch)
                        prev_space = False
                elif not prev_space:
                    buf.append(" ")
                    prev_space = True

            text = "".join(buf)
            if len(text) > MAX_ORDER:
                yield text[:-MAX_ORDER]
                tail = text[-MAX_ORDER:]
            else:
                tail = text

    if tail.strip():
        yield tail


def create_table(conn, order):
    table = f"markov_{order}"
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(f"""
        CREATE TABLE {table} (
            context TEXT NOT NULL,
            symbol TEXT NOT NULL,
            count INTEGER NOT NULL,
            probability REAL,
            PRIMARY KEY (context, symbol)
        )
    """)
    conn.commit()


def count_order(conn, order):
    table = f"markov_{order}"
    sql = f"""
        INSERT INTO {table} (context, symbol, count)
        VALUES (?, ?, ?)
        ON CONFLICT (context, symbol)
        DO UPDATE SET count = count + excluded.count
    """

    batch = Counter()
    for text in iter_blocks():
        limit = len(text) - order
        for i in range(max(0, limit)):
            if order == 0:
                ctx, sym = "", text[i]
            else:
                ctx, sym = text[i:i + order], text[i + order]
            batch[(ctx, sym)] += 1

            if len(batch) >= BATCH_SIZE:
                conn.executemany(sql, [(k, v, c) for (k, v), c in batch.items()])
                conn.commit()
                batch.clear()

    if batch:
        conn.executemany(sql, [(k, v, c) for (k, v), c in batch.items()])
        conn.commit()


def calc_probs(conn, order):
    table = f"markov_{order}"
    idx = f"idx_{table}_ctx"
    conn.execute(f"CREATE INDEX IF NOT EXISTS {idx} ON {table}(context)")
    conn.execute(f"""
        WITH totals AS (
            SELECT context, SUM(count) AS total
            FROM {table}
            GROUP BY context
        )
        UPDATE {table}
        SET probability = CAST(count AS REAL) / (
            SELECT total FROM totals WHERE totals.context = {table}.context
        )
    """)
    conn.commit()


def main():
    conn = get_conn()
    for order in range(MAX_ORDER + 1):
        print(f"order {order}...", flush=True)
        create_table(conn, order)
        count_order(conn, order)
        calc_probs(conn, order)
    conn.close()
    print("done")


if __name__ == "__main__":
    main()
