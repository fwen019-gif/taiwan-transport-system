
from flask import Flask, render_template, request, jsonify

from database import create_database, get_connection
from route_planner import search_direct_route, search_stops

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/stats")
def stats():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM routes")
    routes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM stops")
    stops = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM trips")
    trips = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "routes": routes,
        "stops": stops,
        "trips": trips
    })


@app.route("/search_stops")
def search_stop_api():
    keyword = request.args.get("keyword", "").strip()

    if not keyword:
        return jsonify([])

    results = search_stops(keyword)

    return jsonify(results)


@app.route("/search_route")
def search_route_api():
    start = request.args.get("start", "").strip()
    end = request.args.get("end", "").strip()

    if not start or not end:
        return jsonify({
            "error": "請輸入起點和終點"
        }), 400

    results = search_direct_route(start, end)

    return jsonify(results)


if __name__ == "__main__":
    create_database()
    app.run(debug=True)
