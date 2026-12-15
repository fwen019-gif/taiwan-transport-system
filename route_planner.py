
from database import get_connection


def search_direct_route(start, end):
    """搜尋起點到終點的直達路線"""

    conn = get_connection()
    cursor = conn.cursor()

    sql = """
        SELECT
            r.route_short_name,
            r.route_long_name,
            s1.stop_name AS start_name,
            s2.stop_name AS end_name,
            st1.departure_time,
            st2.arrival_time
        FROM stop_times st1
        JOIN stop_times st2
            ON st1.trip_id = st2.trip_id
        JOIN stops s1
            ON st1.stop_id = s1.stop_id
        JOIN stops s2
            ON st2.stop_id = s2.stop_id
        JOIN trips t
            ON st1.trip_id = t.trip_id
        JOIN routes r
            ON t.route_id = r.route_id
        WHERE s1.stop_name LIKE ?
          AND s2.stop_name LIKE ?
          AND st1.stop_sequence < st2.stop_sequence
        ORDER BY st1.departure_time
        LIMIT 30
    """

    cursor.execute(
        sql,
        (f"%{start}%", f"%{end}%")
    )

    results = cursor.fetchall()
    conn.close()

    return [dict(row) for row in results]


def search_stops(keyword):
    """搜尋站點"""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT stop_id, stop_name, stop_lat, stop_lon
        FROM stops
        WHERE stop_name LIKE ?
        LIMIT 100
        """,
        (f"%{keyword}%",)
    )

    results = cursor.fetchall()
    conn.close()

    return [dict(row) for row in results]

