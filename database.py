
import sqlite3
import os

DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "transport.db"
)


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_database():

    conn = get_connection()
    cursor = conn.cursor()

    # 交通業者
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agencies (
            agency_id TEXT PRIMARY KEY,
            agency_name TEXT
        )
    """)

    # 交通路線
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS routes (
            route_id TEXT PRIMARY KEY,
            agency_id TEXT,
            route_short_name TEXT,
            route_long_name TEXT,
            route_type INTEGER
        )
    """)

    # 交通站點
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stops (
            stop_id TEXT PRIMARY KEY,
            stop_name TEXT,
            stop_lat REAL,
            stop_lon REAL
        )
    """)

    # 班次
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            trip_id TEXT PRIMARY KEY,
            route_id TEXT,
            service_id TEXT,
            direction_id INTEGER
        )
    """)

    # 班次停靠時間
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stop_times (
            trip_id TEXT,
            arrival_time TEXT,
            departure_time TEXT,
            stop_id TEXT,
            stop_sequence INTEGER
        )
    """)

    # 服務日期
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calendar (
            service_id TEXT PRIMARY KEY,
            monday INTEGER,
            tuesday INTEGER,
            wednesday INTEGER,
            thursday INTEGER,
            friday INTEGER,
            saturday INTEGER,
            sunday INTEGER,
            start_date TEXT,
            end_date TEXT
        )
    """)

    # 特殊服務日期
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calendar_dates (
            service_id TEXT,
            date TEXT,
            exception_type INTEGER
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_stops_name
        ON stops(stop_name)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_stop_times_stop
        ON stop_times(stop_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_stop_times_trip
        ON stop_times(trip_id)
    """)

    conn.commit()
    conn.close()

    print("資料庫建立成功！")

