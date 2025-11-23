import hashlib

# 你的原始密钥（wx_key.exe 打印出来的那个）
DB_KEY_HEX = "1ccbf2e04fea4d7c994c0d06e0d1ae68e8f1a1258b7a430f9d3f764c71d96783"

# 你的 message_0.db 路径
DB_PATH = r"D:\User\leoluis0705\Documents\xwechat_files\wxid_kik7370yk02212_25c1\db_storage\message\message_0.db"

KEY_SIZE = 32      # 生成 32 字节 mac_key
SALT_SIZE = 16     # 取前 16 字节作为 salt
DEFAULT_ITER = 256000  # 微信 4.x 使用的迭代次数（文章里明确写了这个值）

with open(DB_PATH, "rb") as f:
    mac_salt = f.read(SALT_SIZE)   # 数据库前 16 字节
print("salt (前16字节):", mac_salt.hex())

raw_key = bytes.fromhex(DB_KEY_HEX)

mac_key = hashlib.pbkdf2_hmac(
    'sha512',
    raw_key,
    mac_salt,
    DEFAULT_ITER,
    KEY_SIZE
)

real_key_bytes = mac_key + mac_salt   # 32字节mac_key + 16字节salt = 48字节
real_key_hex = real_key_bytes.hex()

print("\n>>> 请复制下方这一整串 realKeyHex：\n")
print(real_key_hex)
print("\n总长度:", len(real_key_hex), "个hex字符（应为 96）")
