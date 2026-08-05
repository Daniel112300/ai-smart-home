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
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "migration_name VARCHAR(255) PRIMARY KEY, "
            "applied_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6))"
        )
        cursor.execute("SELECT COUNT(*) FROM schema_migrations")
        migration_count = cursor.fetchone()[0]
        cursor.execute("SHOW TABLES LIKE 'devices'")
        existing_schema = cursor.fetchone() is not None
        if existing_schema and migration_count == 0:
            cursor.executemany(
                "INSERT INTO schema_migrations (migration_name) VALUES (%s)",
                [("001_initial_schema.sql",), ("002_seed_data.sql",)],
            )
            database.commit()

        cursor.execute("SELECT migration_name FROM schema_migrations")
        applied = {row[0] for row in cursor.fetchall()}
        for migration in sorted((BACKEND_DIR / "migrations").glob("*.sql")):
            if migration.name in applied:
                print(f"Skipped: {migration.name}")
                continue
            execute_script(cursor, migration)
            cursor.execute(
                "INSERT INTO schema_migrations (migration_name) VALUES (%s)",
                (migration.name,),
            )
            database.commit()
            print(f"Applied: {migration.name}")
        print("MySQL Database 初始化完成。")
    finally:
        database.close()


if __name__ == "__main__":
    main()
