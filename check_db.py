import sqlite3
import markov

conn = sqlite3.connect(markov.DB_PATH)
tables = {
    row[0]
    for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
}

clean_len = sum(len(block) for block in markov.iter_blocks())
print("clean_len:", clean_len)
print("tables:", len(tables))

for order in range(markov.MAX_ORDER + 1):
    table = f"markov_{order}"
    if table not in tables:
        print(f"order {order}: missing")
        continue

    total = conn.execute(f"SELECT SUM(count) FROM {table}").fetchone()[0] or 0
    nulls = conn.execute(
        f"SELECT COUNT(*) FROM {table} WHERE probability IS NULL"
    ).fetchone()[0]
    bad_sums = conn.execute(f"""
        SELECT COUNT(*) FROM (
            SELECT context
            FROM {table}
            GROUP BY context
            HAVING ABS(SUM(probability) - 1.0) > 1e-6
        )
    """).fetchone()[0]

    print(f"order {order}: total={total}, nulls={nulls}, bad_sums={bad_sums}")

conn.close()
