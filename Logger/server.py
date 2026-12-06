import db
import sensors

import sqlite3

from flask import Flask, render_template, jsonify, request
from waitress import serve


########################################################################
# Flask application setup.

# Create the Flask application instance.
app = Flask(__name__)
# Register the sensor management Blueprint
# (routes: /sensors, /api/sensors).
app.register_blueprint(sensors.sensor_bp)


def get_db():
    """
    Helper to obtain a new SQLite connection with rows returned as
    dictionary-like Row objects. This is used by the API endpoints below.
    """

    conn = db.connect()
    conn.row_factory = sqlite3.Row
    return conn

########################################################################


########################################################################
# Front‑end route.

@app.route('/')
def index():
    """
    Render the main dashboard page. This is the entry point of the web
    application – it loads index.html which likely includes JavaScript
    charts and controls for viewing sensor data.
    """

    return render_template('index.html')

########################################################################


########################################################################
# API endpoints.

# List all sensors.
@app.route('/api/sensors')
def api_sensors():
    """
    Return a JSON array of all sensor definitions, ordered by ID.
    Each object contains the sensor's "id" and "name".
    This data is used by the front‑end to populate dropdowns or labels.
    """

    conn = get_db()
    try:
        # Fetch all rows from the SENSORS table, sorted by ID.
        rows = conn.execute("select ID, NAME from SENSORS order by ID").fetchall()
        # Convert each sqlite3.Row to a plain dict for JSON serialisation.
        sensors = [{"id": r["ID"], "name": r["NAME"]} for r in rows]
        return jsonify(sensors)
    
    finally:
        # Ensure the connection is closed even if an exception occurs.
        conn.close()

# Aggregation bucket sizes accepted by /api/data, in seconds.
# 0 means raw (not aggregated) data.
BUCKET_SIZES = (0, 3600, 86400, 604800, 2592000)

# SQLite stores Unix timestamps as signed 64-bit integers.
MAX_TIMESTAMP = 2**63 - 1

# Bucketed query. For every bucket it returns the median value, the minimum,
# the maximum and the number of samples. SQLite has no median() function, so
# the median is selected as the middle row (or the average of the two middle
# rows when the number of samples is even) using window functions.
# The bucket grid is aligned to the requested "start", not to UTC, so daily
# and weekly buckets match the interval the user selected.
BUCKETED_QUERY = """
    with src as (
        select SENSOR_ID,
               VALUE,
               (DATE_TIME - :start) / :bucket as BUCKET_INDEX
        from MQTT_DATA
        where DATE_TIME >= :start and DATE_TIME <= :end and VALUE is not null
    ),
    stats as (
        select SENSOR_ID, BUCKET_INDEX, VALUE,
               count(*) over (partition by SENSOR_ID, BUCKET_INDEX) as SAMPLES,
               min(VALUE) over (partition by SENSOR_ID, BUCKET_INDEX) as MIN_VALUE,
               max(VALUE) over (partition by SENSOR_ID, BUCKET_INDEX) as MAX_VALUE,
               row_number() over (partition by SENSOR_ID, BUCKET_INDEX
                                  order by VALUE) as ROW_INDEX
        from src
    )
    select SENSOR_ID,
           :start + BUCKET_INDEX * :bucket as DATE_TIME,
           avg(VALUE) as VALUE,
           min(MIN_VALUE) as MIN,
           max(MAX_VALUE) as MAX,
           max(SAMPLES) as SAMPLES
    from stats
    where ROW_INDEX in ((SAMPLES + 1) / 2, (SAMPLES + 2) / 2)
    group by SENSOR_ID, BUCKET_INDEX
    order by DATE_TIME, SENSOR_ID
"""


# Median aggregation is used up to this range. Longer ranges use the mean.
MEDIAN_MAX_RANGE = 1095 * 86400

# Mean query. Used for ranges longer than MEDIAN_MAX_RANGE: with such large
# buckets a single failed reading is negligible, and an exact median over
# millions of rows is too expensive for the dashboard.
MEAN_QUERY = """
    select SENSOR_ID,
           :start + ((DATE_TIME - :start) / :bucket) * :bucket as DATE_TIME,
           avg(VALUE) as VALUE,
           min(VALUE) as MIN,
           max(VALUE) as MAX,
           count(*) as SAMPLES
    from MQTT_DATA
    where DATE_TIME >= :start and DATE_TIME <= :end and VALUE is not null
    group by SENSOR_ID, (DATE_TIME - :start) / :bucket
    order by DATE_TIME, SENSOR_ID
"""


# Fetch historical measurement data.
@app.route('/api/data')
def api_data():
    """
    Return a JSON array of measurement records within a given time interval.

    Query parameters:
        start  – Unix timestamp (integer) beginning of the interval (inclusive)
        end    – Unix timestamp (integer) end of the interval (inclusive)
        bucket – aggregation bucket in seconds: 0 (raw, the default), 3600,
                 86400, 604800 or 2592000

    Returns:
        200 – array of objects with keys: sensor_id, date_time, value.
              Aggregated records also carry min, max and samples.
        400 – if "start" or "end" is missing, or "bucket" is not supported
    """

    # Extract query parameters, cast to int.
    start = request.args.get("start", type = int)
    end = request.args.get("end", type = int)
    bucketText = request.args.get("bucket")

    # Validate that both parameters are present.
    if start is None or end is None:
        return jsonify({"error": "start and end query parameters required"}), 400

    # Reject negative timestamps, reversed intervals and values that do not
    # fit into SQLite's signed 64-bit integer.
    if start < 0 or start > end or end > MAX_TIMESTAMP:
        return jsonify({
            "error": "start must be non-negative, end must be a valid timestamp, and start must not exceed end"
        }), 400

    # An absent "bucket" means raw data; any other value must be supported.
    bucket = 0
    if bucketText is not None:
        try:
            bucket = int(bucketText)
        except ValueError:
            return jsonify({"error": "bucket must be an integer"}), 400
    if bucket not in BUCKET_SIZES:
        return jsonify({"error": "unsupported bucket size"}), 400

    conn = get_db()
    try:
        if bucket == 0:
            # Fetch raw data points within the requested range.
            rows = conn.execute("""
                select SENSOR_ID, DATE_TIME, VALUE
                from MQTT_DATA
                where DATE_TIME >= ? and DATE_TIME <= ?
                order by DATE_TIME""",
                (start, end)
            ).fetchall()

            # Build a list of dictionaries for the JSON response.
            data = []
            for r in rows:
                data.append({
                    "sensor_id": r["SENSOR_ID"],
                    "date_time": r["DATE_TIME"],
                    "value": r["VALUE"]
                })
        else:
            # Aggregated data. NULL values (lost measurements) are skipped,
            # so a bucket without a single reading is absent from the result
            # and the chart shows a gap there. Long ranges use the mean, the
            # shorter ones use the median.
            query = MEAN_QUERY if end - start > MEDIAN_MAX_RANGE else BUCKETED_QUERY
            rows = conn.execute(query, {
                "start": start, "end": end, "bucket": bucket}).fetchall()

            data = []
            for r in rows:
                data.append({
                    "sensor_id": r["SENSOR_ID"],
                    "date_time": r["DATE_TIME"],
                    "value": r["VALUE"],
                    "min": r["MIN"],
                    "max": r["MAX"],
                    "samples": r["SAMPLES"]
                })
        return jsonify(data)

    finally:
        conn.close()

########################################################################


########################################################################
# Application entry point.

if __name__ == '__main__':
    # Make sure the database and tables exist before starting
    # the server.
    db.create_database()
    # Run the app using Waitress (production WSGI server)
    # on localhost:5000.
    serve(app, host = '127.0.0.1', port = 5000)

########################################################################
