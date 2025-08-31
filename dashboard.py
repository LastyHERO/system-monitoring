import sqlite3
import streamlit as st
import pandas as pd
import plotly.express as px
import time
from datetime import datetime, timedelta
import pytz  # Добавляем для работы с часовыми поясами

# Настраиваем страницу
st.set_page_config(page_title="Мониторинг", layout="wide")
st.title("🚀 Мониторинг в реальном времени")
st.markdown("Данные обновляются автоматически каждую минуту")
st.markdown("---")


# Функция для загрузки данных
def load_data():
    try:
        conn = sqlite3.connect('monitoring.db')

        # Получаем ВСЕ данные
        df = pd.read_sql_query("""
            SELECT 
                id, 
                url, 
                status_code, 
                response_time_ms, 
                error_message, 
                timestamp 
            FROM checks 
            ORDER BY timestamp DESC 
        """, conn)

        conn.close()

        if not df.empty:
            # Конвертируем timestamp в datetime с указанием часового пояса
            df['timestamp'] = pd.to_datetime(df['timestamp']).dt.tz_localize('UTC').dt.tz_convert('Europe/Moscow')

        return df
    except Exception as e:
        st.error(f"Ошибка загрузки данных: {e}")
        return pd.DataFrame()


# Загружаем данные
df = load_data()

if df.empty:
    st.warning("⏳ В базе данных пока нет записей. Данные начнут появляться через минуту...")
else:
    st.success(f"✅ Загружено {len(df)} записей")

    # Последние проверки
    st.subheader("📊 Последние проверки")
    latest_checks = df.head(20).copy()


    def color_status(val):
        if val == 200:
            color = 'green'
        elif isinstance(val, int) and 400 <= val < 500:
            color = 'orange'
        elif isinstance(val, int) and val >= 500:
            color = 'red'
        else:
            color = 'red'
        return f'color: {color}; font-weight: bold;'


    # Отображаем временные метки в локальном времени
    display_df = latest_checks.copy()
    display_df['local_time'] = display_df['timestamp'].dt.strftime('%H:%M:%S')

    styled_df = display_df[['local_time', 'url', 'status_code', 'response_time_ms']].style.map(color_status,
                                                                                               subset=['status_code'])
    styled_df = styled_df.format({
        'response_time_ms': '{:.2f} ms'
    })

    st.dataframe(styled_df, height=300, width='stretch')

    # Статистика
    st.subheader("📈 Статистика")
    total_checks = len(df)
    success_checks = len(df[df['status_code'] == 200])
    uptime_percent = (success_checks / total_checks) * 100 if total_checks > 0 else 0

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Всего проверок", total_checks)
    with col2:
        st.metric("Успешных", success_checks)
    with col3:
        st.metric("Доступность", f"{uptime_percent:.1f}%")

    # График - исправленная версия
    st.subheader("📊 Время ответа в реальном времени")

    if len(df) > 1:
        # Получаем текущее время в том же часовом поясе, что и данные
        current_time = pd.Timestamp.now(tz='Europe/Moscow')
        time_threshold = current_time - timedelta(minutes=10)  # Увеличим до 10 минут для надежности

        # Фильтруем данные
        chart_data = df[df['timestamp'] > time_threshold]

        st.write(f"Данные за последние 10 минут: {len(chart_data)} записей")
        st.write(f"Текущее время: {current_time.strftime('%H:%M:%S')}")
        st.write(f"Порог отбора: {time_threshold.strftime('%H:%M:%S')}")

        if not chart_data.empty:
            # Сортируем по времени для правильного отображения на графике
            chart_data = chart_data.sort_values('timestamp')

            fig = px.line(
                chart_data,
                x='timestamp',
                y='response_time_ms',
                color='url',
                title='Время ответа серверов (последние 10 минут)',
                labels={'response_time_ms': 'Время (мс)', 'timestamp': 'Время'}
            )
            fig.update_layout(height=400, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

            # Показываем сырые данные для отладки
            with st.expander("📋 Показать сырые данные для графика"):
                st.write(chart_data[['timestamp', 'url', 'response_time_ms']])
        else:
            st.warning("❌ Нет данных за последние 10 минут")
            st.info("Последние доступные записи:")
            st.write(df[['timestamp', 'url']].head(5))

    else:
        st.info("Нужно больше данных для построения графика...")

# Отладочная информация
st.markdown("---")
st.subheader("🔍 Отладочная информация")
if not df.empty:
    st.write(f"Текущее время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    st.write(f"Самая старая запись: {df['timestamp'].min()}")
    st.write(f"Самая новая запись: {df['timestamp'].max()}")
    st.write(f"Всего записей в базе: {len(df)}")

# Автообновление дашборда
time.sleep(10)
st.rerun()