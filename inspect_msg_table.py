import sqlite3

DB_PATH = r"C:\ai_gf\message_0_plain.db"
TABLE = "Msg_53f92c7a42de6a11e0f93a77ec473c42"  # 你的真实消息表名

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

print("=== Msg 表字段 ===")
cur.execute(f"PRAGMA table_info({TABLE});")
cols = cur.fetchall()

for c in cols:
    print(c)

conn.close()
