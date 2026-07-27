from pathlib import Path
import sys

import mysql.connector


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.config import AppConfig


def execute_script(cursor, path):
    statements = path.read_text(encoding="utf-8").split(";")
    for statement in statements:
        if statement.strip():
            cursor.execute(statement)


def main():
    server = mysql.connector.connect(
        host=AppConfig.DB_HOST,
        port=AppConfig.DB_PORT,
        user=AppConfig.DB_USER,
        password=AppConfig.DB_PASSWORD,
    )
    cursor = server.cursor()
    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{AppConfig.DB_NAME}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    server.close()

    database = mysql.connector.connect(
        host=AppConfig.DB_HOST,
        port=AppConfig.DB_PORT,
        database=AppConfig.DB_NAME,
        user=AppConfig.DB_USER,
        password=AppConfig.DB_PASSWORD,
    )
    try:
        cursor = database.cursor()
        execute_script(cursor, BACKEND_DIR / "migrations" / "001_initial_schema.sql")
        execute_script(cursor, BACKEND_DIR / "migrations" / "002_seed_data.sql")
        database.commit()
        print("MySQL Database 初始化完成。")
    finally:
        database.close()


if __name__ == "__main__":
    main()
