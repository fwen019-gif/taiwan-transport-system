

import csv
import io
import os
import zipfile
import requests
import sqlite3

from database import create_database, get_connection


# 台灣公開 GTFS 資料下載網址
GTFS_URL = "https://gtfs-source-feeds.transit.land/taiwan-tdx.zip"

# 暫存 ZIP 檔案
ZIP_FILE = "taiwan_gtfs.zip"


def download_gtfs():

    print("開始下載全台交通資料...")

    response = requests.get(
        GTFS_URL,
        timeout=(30, 300),
        stream=True
    )

    response.raise_for_status()

    with open(ZIP_FILE, "wb") as file:

        for chunk in response.iter_content(chunk_size=1024 * 1024):

            if chunk:
                file.write(chunk)

    print("交通資料下載完成！")


def find_gtfs_file(z, filename):

    for name in z.namelist():

        if name.lower().split("/")[-1] == filename.lower():
            return name

    return None


def import_csv(z, filename, table, columns, convert):

    file_name = find_gtfs_file(z, filename)

    if not file_name:
        print(f"沒有找到 {filename}，跳過。")
        return 0

    print(f"開始匯入 {filename}...")

    count = 0
    batch = []

    with z.open(file_name) as file:

        text_file = io.TextIOWrapper(
            file,
            encoding="utf-8-sig",
            newline=""
        )

        reader = csv.DictReader(text_file)

        placeholders = ",".join(["?"] * len(columns))

        sql = f"""
            INSERT OR REPLACE INTO {table}
            ({",".join(columns)})
            VALUES ({placeholders})
        """

        for row in reader:

            try:
                values = convert(row)

                if not values or any(v is None for v in values):
                    continue

                batch.append(values)

                if len(batch) >= 5000:

                    get_cursor.executemany(sql, batch)
                    count += len(batch)
                    batch.clear()

            except (ValueError, TypeError, KeyError):
                continue

        if batch:
            get_cursor.executemany(sql, batch)
            count += len(batch)

    print(f"{filename} 匯入 {count} 筆資料")

    return count


get_cursor = None


def import_data():

    global get_cursor

    create_database()

    conn = get_connection()
    get_cursor = conn.cursor()

    try:

        download_gtfs()

        with zipfile.ZipFile(ZIP_FILE, "r") as z:

            print("開始整理交通資料...")

            # 清除舊資料
            for table in [
                "stop_times",
                "calendar_dates",
                "calendar",
                "trips",
                "routes",
                "stops",
                "agencies"
            ]:
                get_cursor.execute(f"DELETE FROM {table}")

            # 業者資料
            import_csv(
                z, "agency.txt", "agencies",
                ["agency_id", "agency_name"],
                lambda r: (
                    r.get("agency_id") or "default",
                    r.get("agency_name")
                )
            )

            # 路線資料
            import_csv(
                z, "routes.txt", "routes",
                [
                    "route_id",
                    "agency_id",
                    "route_short_name",
                    "route_long_name",
                    "route_type"
                ],
                lambda r: (
                    r.get("route_id"),
                    r.get("agency_id"),
                    r.get("route_short_name", ""),
                    r.get("route_long_name", ""),
                    int(r.get("route_type") or 3)
                )
            )

            # 站點資料
            import_csv(
                z, "stops.txt", "stops",
                [
                    "stop_id",
                    "stop_name",
                    "stop_lat",
                    "stop_lon"
                ],
                lambda r: (
                    r.get("stop_id"),
                    r.get("stop_name", ""),
                    float(r["stop_lat"]),
                    float(r["stop_lon"])
                ) if r.get("stop_lat") and r.get("stop_lon") else None
            )

            # 班次資料
            import_csv(
                z, "trips.txt", "trips",
                [
                    "trip_id",
                    "route_id",
                    "service_id",
                    "direction_id"
                ],
                lambda r: (
                    r.get("trip_id"),
                    r.get("route_id"),
                    r.get("service_id"),
                    int(r.get("direction_id") or 0)
                )
            )

            # 班次停靠時間
            import_csv(
                z, "stop_times.txt", "stop_times",
                [
                    "trip_id",
                    "arrival_time",
                    "departure_time",
                    "stop_id",
                    "stop_sequence"
                ],
                lambda r: (
                    r.get("trip_id"),
                    r.get("arrival_time", ""),
                    r.get("departure_time", ""),
                    r.get("stop_id"),
                    int(r.get("stop_sequence") or 0)
                )
            )

            # 每週服務日期
            import_csv(
                z, "calendar.txt", "calendar",
                [
                    "service_id",
                    "monday",
                    "tuesday",
                    "wednesday",
                    "thursday",
                    "friday",
                    "saturday",
                    "sunday",
                    "start_date",
                    "end_date"
                ],
                lambda r: (
                    r.get("service_id"),
                    int(r.get("monday") or 0),
                    int(r.get("tuesday") or 0),
                    int(r.get("wednesday") or 0),
                    int(r.get("thursday") or 0),
                    int(r.get("friday") or 0),
                    int(r.get("saturday") or 0),
                    int(r.get("sunday") or 0),
                    r.get("start_date"),
                    r.get("end_date")
                )
            )

            # 特殊服務日期
            import_csv(
                z, "calendar_dates.txt", "calendar_dates",
                [
                    "service_id",
                    "date",
                    "exception_type"
                ],
                lambda r: (
                    r.get("service_id"),
                    r.get("date"),
                    int(r.get("exception_type") or 1)
                )
            )

        conn.commit()

        print("==========================")
        print("全台交通資料匯入完成！")
        print("SQLite 資料庫更新成功！")
        print("==========================")

    except Exception as e:

        conn.rollback()
        print("資料匯入失敗：", e)
        raise

    finally:

        conn.close()
        get_cursor = None


if __name__ == "__main__":
    import_data()
