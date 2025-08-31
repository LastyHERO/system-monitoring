import sqlite3
import requests
import time
import threading
import subprocess
import sys


def check_site(url):
    """Функция для проверки одного сайта. Возвращает словарь с данными."""
    try:
        response = requests.get(url, timeout=10)
        return {
            'url': url,
            'status': response.status_code,
            'response_time_ms': round(response.elapsed.total_seconds() * 1000, 2),
            'error': None
        }
    except requests.exceptions.RequestException as e:
        return {
            'url': url,
            'status': 'ERROR',
            'response_time_ms': None,
            'error': str(e)
        }


def read_sites_from_file(filename):
    """Читает файл и возвращает список сайтов для проверки."""
    sites = []
    try:
        with open(filename, 'r') as file:
            for line in file:
                site = line.strip()
                if site:
                    sites.append(site)
        return sites
    except FileNotFoundError:
        print(f"Ошибка: Файл {filename} не найден!")
        return []


def init_database():
    """Создает базу данных и таблицу."""
    conn = sqlite3.connect('monitoring.db')
    cursor = conn.cursor()
    create_table_query = """
    CREATE TABLE IF NOT EXISTS checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        url TEXT NOT NULL,
        status_code INTEGER,
        response_time_ms REAL,
        error_message TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    cursor.execute(create_table_query)
    conn.commit()
    conn.close()
    print("База данных инициализирована.")


def save_to_database(url, status_code, response_time_ms, error_message):
    """Сохраняет результат одной проверки в базу данных."""
    conn = sqlite3.connect('monitoring.db')
    cursor = conn.cursor()
    insert_query = """
    INSERT INTO checks (url, status_code, response_time_ms, error_message)
    VALUES (?, ?, ?, ?);
    """
    cursor.execute(insert_query, (url, status_code, response_time_ms, error_message))
    conn.commit()
    conn.close()


def run_monitoring():
    """Запускает одну итерацию мониторинга всех сайтов."""
    sites_list = read_sites_from_file('sites.txt')

    if not sites_list:
        print("Нет сайтов для проверки.")
        return

    current_time = time.strftime('%H:%M:%S')
    print(f"\n[{current_time}] Запуск проверки {len(sites_list)} сайтов...")

    for site_url in sites_list:
        result = check_site(site_url)

        status_code_for_db = result['status'] if isinstance(result['status'], int) else None
        save_to_database(result['url'], status_code_for_db, result['response_time_ms'], result['error'])

        status_display = result['status']
        time_display = f"{result['response_time_ms']} ms" if result['response_time_ms'] is not None else "N/A"
        print(f"  {result['url'][:40]:<40} | {str(status_display):<10} | {time_display}")

def monitoring_worker():
    """Рабочий процесс для периодического мониторинга."""
    init_database()
    while True:
        run_monitoring()
        # ИЗМЕНЕНИЕ: проверяем каждую минуту вместо 20 секунд
        print(f"[{time.strftime('%H:%M:%S')}] Следующая проверка через 60 секунд...")
        time.sleep(60)  # Проверяем каждые 60 секунд (1 минута)


def run_dashboard():
    """Запускает Streamlit дашборд."""
    try:
        print("Запуск дашборда на http://localhost:8501...")
        # УБИРАЕМ проблемный параметр --server.address
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            "dashboard.py", "--server.port", "8501"
        ])
    except KeyboardInterrupt:
        print("Дашборд остановлен.")


if __name__ == "__main__":
    print("🚀 Запуск системы мониторинга...")
    print("📊 Проверка сайтов каждую минуту")
    print("🌐 Дашборд: http://localhost:8501")
    print("Нажмите Ctrl+C для остановки")

    # Запускаем мониторинг в отдельном потоке
    monitor_thread = threading.Thread(target=monitoring_worker, daemon=True)
    monitor_thread.start()

    # Запускаем дашборд в основном потоке
    try:
        run_dashboard()
    except KeyboardInterrupt:
        print("\nСистема мониторинга остановлена.")