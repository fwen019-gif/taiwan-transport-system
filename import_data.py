
import csv
import io
import os
import zipfile
import requests

from database import create_database, get_connection


GTFS_URL = "https://gtfs-source-feeds.transit.land/taiwan-tdx.zip"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ZIP_FILE = os.path.join(BASE_DIR, "taiwan_gtfs.zip")


def download_gtfs():

    print("開始下載全台交通資料...")

    response = requests.get(
        GTFS_URL,
        timeout=(30, 300),
        stream=True
    )

    response.raise_for_status()

    with open(ZIP_FILE, "wb") as file:

        for chunk in response.iter_content(1024 * 1024):

            if chunk:
                file.write(chunk)

    if not zipfile.is_zipfile(ZIP_FILE):
        raise ValueError("下載的檔案不是有效的 ZIP")

    print("下載完成！")


def find_gtfs_file(z, filename):

    matches = [
        name for name in z.namelist()
        if name.lower().split("/")[-1] == filename.lower()
    ]

    if len(matches) > 1:
        raise ValueError(
            f"ZIP 裡有多個 {filename}，無法安全判斷"
        )

    return matches[0] if matches else None


def to_float(value):

    if not value:
        return None

    return float(value)


def import_csv(z, cursor, filename, table, columns, convert):

    file_name = find_gtfs_file(z, filename)

    if not file_name:
        print(f"{filename} 不存在，跳過。")
        return 0

    print(f"開始匯入 {filename}...")

    count = 0
    batch = []

    placeholders = ",".join(["?"] * len(columns))

    sql = (
        f"INSERT OR REPLACE INTO {table} "
        f"({','.join(columns)}) "
        f"VALUES ({placeholders})"
    )

    with z.open(file_name) as file:

        text_file = io.TextIOWrapper(
            file,
            encoding="utf-8-sig",
            newline=""
        )

        reader = csv.DictReader(text_file)

        for row in reader:

            try:
                values = convert(row)

                if values is None:
                    continue

                batch.append(values)

                if len(batch) >= 5000:
                    cursor.executemany(sql, batch)
                    count += len(batch)
                    batch.clear()

            except (ValueError, TypeError, KeyError):
                continue

        if batch:
            cursor.executemany(sql, batch)
            count += len(batch)

    print(f"{filename} 匯入 {count} 筆")
    return count


def import_data():

    create_database()

    download_gtfs()

    conn = get_connection()
    cursor = conn.cursor()

    try:

        with zipfile.ZipFile(ZIP_FILE, "r") as z:

            files = {
                name.lower().split("/")[-1]
                for name in z.namelist()
            }

            required = [
                "agency.txt",
                "routes.txt",
                "stops.txt",
                "trips.txt",
                "stop_times.txt"
            ]

            for filename in required:
                if filename not in files:
                    raise ValueError(
                        f"GTFS 缺少必要檔案：{filename}"
                    )

            if (
                "calendar.txt" not in files
                and "calendar_dates.txt" not in files
            ):
                raise ValueError(
                    "GTFS 缺少 calendar.txt 和 calendar_dates.txt"
                )

            print("開始匯入資料庫...")

            # 清除舊資料
            tables = [
                "stop_times",
                "calendar_dates",
                "calendar",
                "trips",
                "routes",
                "stops",
                "agencies"
            ]

            for table in tables:
                cursor.execute(f"DELETE FROM {table}")

            # 交通業者
            import_csv(
                z, cursor, "agency.txt", "agencies",
                ["agency_id", "agency_name"],
                lambda r: (
                    r.get("agency_id") or "default",
                    r.get("agency_name", "")
                )
            )

            # 交通路線
            import_csv(
                z, cursor, "routes.txt", "routes",
                [
                    "route_id",
                    "agency_id",
                    "route_short_name",
                    "route_long_name",
                    "route_type"
                ],
                lambda r: (
                    r["route_id"],
                    r.get("agency_id") or None,
                    r.get("route_short_name", ""),
                    r.get("route_long_name", ""),
                    int(r.get("route_type") or 3)
                ) if r.get("route_id") else None
            )

            # 交通站點
            import_csv(
                z, cursor, "stops.txt", "stops",
                [
                    "stop_id",
                    "stop_name",
                    "stop_lat",
                    "stop_lon"
                ],
                lambda r: (
                    r["stop_id"],
                    r.get("stop_name", ""),
                    to_float(r.get("stop_lat")),
                    to_float(r.get("stop_lon"))
                ) if r.get("stop_id") else None
            )

            # 班次
            import_csv(
                z, cursor, "trips.txt", "trips",
                [
                    "trip_id",
                    "route_id",
                    "service_id",
                    "direction_id"
                ],
                lambda r: (
                    r["trip_id"],
                    r["route_id"],
                    r["service_id"],
                    int(r.get("direction_id") or 0)
                ) if (
                    r.get("trip_id")
                    and r.get("route_id")
                    and r.get("service_id")
                ) else None
            )

            # 班次停靠時間
            import_csv(
                z, cursor, "stop_times.txt", "stop_times",
                [
                    "trip_id",
                    "arrival_time",
                    "departure_time",
                    "stop_id",
                    "stop_sequence"
                ],
                lambda r: (
                    r["trip_id"],
                    r["arrival_time"],
                    r["departure_time"],
                    r["stop_id"],
                    int(r["stop_sequence"])
                ) if (
                    r.get("trip_id")
                    and r.get("arrival_time")
                    and r.get("departure_time")
                    and r.get("stop_id")
                    and r.get("stop_sequence")
                ) else None
            )

            # 每週服務日期
            import_csv(
                z, cursor, "calendar.txt", "calendar",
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
                    r["service_id"],
                    int(r.get("monday") or 0),
                    int(r.get("tuesday") or 0),
                    int(r.get("wednesday") or 0),
                    int(r.get("thursday") or 0),
                    int(r.get("friday") or 0),
                    int(r.get("saturday") or 0),
                    int(r.get("sunday") or 0),
                    r["start_date"],
                    r["end_date"]
                ) if r.get("service_id") else None
            )

            # 特殊服務日期
            import_csv(
                z, cursor, "calendar_dates.txt",
                "calendar_dates",
                [
                    "service_id",
                    "date",
                    "exception_type"
                ],
                lambda r: (
                    r["service_id"],
                    r["date"],
                    int(r["exception_type"])
                ) if (
                    r.get("service_id")
                    and r.get("date")
                    and r.get("exception_type")
                ) else None
            )

        conn.commit()

        print("==========================")
        print("交通資料匯入完成！")
        print("==========================")

        # 顯示匯入筆數
        for table in [
            "agencies",
            "routes",
            "stops",
            "trips",
            "stop_times"
        ]:
            cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            )
            print(table, "：", cursor.fetchone()[0], "筆")

    except Exception as e:

        conn.rollback()
        print("資料匯入失敗：", e)
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    import_data()
