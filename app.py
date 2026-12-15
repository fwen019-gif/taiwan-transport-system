
from flask import Flask, render_template, request, jsonify
from database import get_connection, create_database

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


# 搜尋站點
@app.route("/search_stops")
def search_stops():

    keyword = request.args.get("keyword", "").strip()

    if not keyword:
        return jsonify([])

    conn = get_connection()

    rows = conn.execute("""
        SELECT stop_id, stop_name, stop_lat, stop_lon
        FROM stops
        WHERE stop_name LIKE ?
        LIMIT 30
    """, ("%" + keyword + "%",)).fetchall()

    conn.close()

    return jsonify([dict(row) for row in rows])


# 交通資料統計
@app.route("/stats")
def stats():

    conn = get_connection()

    routes = conn.execute(
        "SELECT COUNT(*) FROM routes"
    ).fetchone()[0]

    stops = conn.execute(
        "SELECT COUNT(*) FROM stops"
    ).fetchone()[0]

    trips = conn.execute(
        "SELECT COUNT(*) FROM trips"
    ).fetchone()[0]

    conn.close()

    return jsonify({
        "routes": routes,
        "stops": stops,
        "trips": trips
    })


# 搜尋直達交通路線
@app.route("/search_route")
def search_route():

    start = request.args.get("start", "").strip()
    end = request.args.get("end", "").strip()

    if not start or not end:
        return jsonify({"error": "請輸入起點和終點"})

    conn = get_connection()

    rows = conn.execute("""
        SELECT DISTINCT
            r.route_short_name,
            r.route_long_name,
            s1.stop_name AS start_name,
            s2.stop_name AS end_name,
            t1.departure_time,
            t2.arrival_time
        FROM stops s1
        JOIN stop_times t1
            ON s1.stop_id = t1.stop_id
        JOIN stop_times t2
            ON t1.trip_id = t2.trip_id
        JOIN trips tr
            ON t1.trip_id = tr.trip_id
        JOIN routes r
            ON tr.route_id = r.route_id
        JOIN stops s2
            ON t2.stop_id = s2.stop_id
        WHERE s1.stop_name LIKE ?
          AND s2.stop_name LIKE ?
          AND t1.stop_sequence < t2.stop_sequence
        ORDER BY t1.departure_time
        LIMIT 30
    """, ("%" + start + "%", "%" + end + "%")).fetchall()

    conn.close()

    return jsonify([dict(row) for row in rows])


if __name__ == "__main__":

    create_database()

    app.run(debug=True)

