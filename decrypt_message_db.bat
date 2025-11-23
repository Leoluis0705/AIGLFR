@echo off
setlocal

echo ========= 微信数据库解密工具 =========

REM ==== 你的数据库路径 ====
set DB_PATH=D:\User\leoluis0705\Documents\xwechat_files\wxid_kik7370yk02212_25c1\db_storage\message\message_0.db

REM ==== 解密输出路径 ====
set OUT_DB=C:\ai_gf\message_0_decrypted.db

REM ==== 你的 64 字节 key ====
set KEY=1ccbf2e04fea4d7c994c0d06e0d1ae68e8f1a1258b7a430f9d3f764c71d96783

REM ==== SQLCipher 可执行文件位置 ====
set SQLCIPHER=C:\ai_gf\sqlcipher\sqlcipher.exe

echo 使用密钥解密数据库...
"%SQLCIPHER%" "%DB_PATH%" ^
  "PRAGMA key = 'x%KEY%';" ^
  "ATTACH DATABASE '%OUT_DB%' AS plaintext KEY '';" ^
  "SELECT sqlcipher_export('plaintext');" ^
  "DETACH DATABASE plaintext;" ^
  ".quit"

echo.
echo 🎉 解密完成！输出文件位置：
echo     %OUT_DB%
echo.
pause
