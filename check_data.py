import sqlite3
import pandas as pd
from datetime import datetime


def check_database():
    print("🔍 Проверка базы данных...")

    try:
        conn = sqlite3.connect('monitoring.db')

        # Проверяем структуру таблицы
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(checks);")
        columns = cursor.fetchall()
        print("Структура таблицы:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")

        # Проверяем данные
        df = pd.read_sql_query("SELECT * FROM checks ORDER BY timestamp DESC LIMIT 5;", conn)
        print(f"\nПоследние 5 записей:")
        if df.empty:
            print("  Таблица пуста!")
        else:
            print(df.to_string())

            # Проверяем временные метки
            print(f"\nТип данных timestamp: {type(df['timestamp'].iloc[0])}")
            print(f"Пример timestamp: {df['timestamp'].iloc[0]}")

        conn.close()

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    check_database()