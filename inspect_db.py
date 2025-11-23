import sqlite3

DB_PATH = r"C:\ai_gf\message_0_plain.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

print("=== 数据库中的表 ===")
cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
for row in cur.fetchall():
    print(row[0])

conn.close()
