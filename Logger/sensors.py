import sqlite3
import const

from flask import Blueprint, jsonify, request, render_template, Response, current_app
from functools import wraps


########################################################################
# Hardcoded credentials for simple home use.

USERNAME = 'admin'
PASSWORD = 'greenhouse'

########################################################################


########################################################################
# Sensor ID and name rules.

# IDs supported by the firmware: battery (1, 2) and temperature sensors
# (100-109).
SENSOR_IDS = (1, 2) + tuple(range(100, 110))
# Maximum sensor name length in characters.
SENSOR_NAME_MAX = 100


def parse_sensor_id(value):
    """Return a valid sensor ID or None."""

    if type(value) is not int:
        return None
    if value not in SENSOR_IDS:
        return None
    return value


def parse_sensor_name(value):
    """Return a normalized sensor name or None."""

    if type(value) is not str:
        return None
    name = value.strip()
    if not 1 <= len(name) <= SENSOR_NAME_MAX:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in name):
        return None
    return name

########################################################################


########################################################################
# Blueprint setup.

# Create a Blueprint named 'sensor_bp' to group all sensor-related routes.
# This Blueprint will be registered later in the main Flask application.

sensor_bp = Blueprint('sensor_bp', __name__)

########################################################################


########################################################################
# Authentication handlers.

def check_auth(username, password):
    """Check if username/password match the predefined ones."""

    return username == USERNAME and password == PASSWORD


def authenticate():
    """Send a 401 response that triggers a basic auth dialog."""

    return Response(
        'Authentication required.',
        401,
        {'WWW-Authenticate': 'Basic realm="Greenhouse Sensors"'}
    )


def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

########################################################################


def get_db():
    """
    Helper function to open a new SQLite connection.
    The connection is configured to return rows as sqlite3.Row objects,
    allowing access to columns by name (e.g., row['NAME']).
    """

    conn = sqlite3.connect(const.DATABASE_FILE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


########################################################################
# Front‑end page.

@sensor_bp.route('/sensors')
@requires_auth
def sensors_page():
    """
    Render the sensors management HTML page.
    This page likely provides a UI for adding, updating, and deleting
    sensors.
    """

    return render_template('sensors.html')

########################################################################


########################################################################
# API endpoints.

@sensor_bp.route('/api/sensors', methods=['POST'])
@requires_auth
def api_add_sensor():
    """
    Add a new sensor to the SENSORS table.

    Expected JSON body:
        {
            "id": <integer>,   # 1, 2 or 100-109
            "name": <string>   # 1-100 characters, no control characters
        }

    Returns:
        201 – sensor successfully added
        400 – invalid JSON, ID or name
        409 – sensor with the given ID already exists
        500 – database error
    """

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON object required"}), 400

    sensor_id = parse_sensor_id(data.get('id'))
    if sensor_id is None:
        return jsonify({"error": "id must be one of 1, 2, 100-109"}), 400

    name = parse_sensor_name(data.get('name'))
    if name is None:
        return jsonify({"error": "name must be a string of 1-100 characters without control characters"}), 400

    conn = get_db()
    try:
        try:
            conn.execute("INSERT INTO SENSORS (ID, NAME) VALUES (?, ?)", (sensor_id, name))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()
            return jsonify({"error": f"Sensor with ID {sensor_id} already exists"}), 409

        return jsonify({"message": "Sensor added", "id": sensor_id, "name": name}), 201

    except sqlite3.Error:
        conn.rollback()
        current_app.logger.exception("Failed to add sensor")
        return jsonify({"error": "Database error"}), 500

    finally:
        conn.close()


@sensor_bp.route('/api/sensors/<int:sensor_id>', methods=['PUT'])
@requires_auth
def api_update_sensor(sensor_id):
    """
    Update the name of an existing sensor.

    URL parameter:
        sensor_id – integer ID of the sensor to update (1, 2 or 100-109)

    Expected JSON body:
        {
            "name": <string>   # 1-100 characters, no control characters
        }

    Returns:
        200 – sensor successfully updated
        400 – invalid JSON, ID or name
        404 – sensor not found
        500 – database error
    """

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON object required"}), 400

    if parse_sensor_id(sensor_id) is None:
        return jsonify({"error": "id must be one of 1, 2, 100-109"}), 400

    name = parse_sensor_name(data.get('name'))
    if name is None:
        return jsonify({"error": "name must be a string of 1-100 characters without control characters"}), 400

    conn = get_db()
    try:
        cur = conn.execute("UPDATE SENSORS SET NAME = ? WHERE ID = ?", (name, sensor_id))
        if cur.rowcount == 0:
            return jsonify({"error": "Sensor not found"}), 404

        conn.commit()
        return jsonify({"message": "Sensor updated", "id": sensor_id, "name": name})

    except sqlite3.Error:
        conn.rollback()
        current_app.logger.exception("Failed to update sensor %s", sensor_id)
        return jsonify({"error": "Database error"}), 500

    finally:
        conn.close()


@sensor_bp.route('/api/sensors/<int:sensor_id>', methods=['DELETE'])
@requires_auth
def api_delete_sensor(sensor_id):
    """
    Delete a sensor from the SENSORS table.

    The operation is only allowed if there are no associated data points
    in the MQTT_DATA table, to prevent orphaned records.

    URL parameter:
        sensor_id – integer ID of the sensor to delete

    Returns:
        200 – sensor successfully deleted
        400 – invalid ID
        404 – sensor not found
        409 – sensor has associated data (deletion blocked)
        500 – database error
    """

    if parse_sensor_id(sensor_id) is None:
        return jsonify({"error": "id must be one of 1, 2, 100-109"}), 400

    conn = get_db()
    try:
        # Count how many MQTT_DATA rows reference this sensor.
        data_count = conn.execute("SELECT COUNT(*) FROM MQTT_DATA WHERE SENSOR_ID = ?", (sensor_id,)).fetchone()[0]
        if data_count > 0:
            return jsonify({"error": f"Cannot delete sensor with {data_count} data points. Delete data first."}), 409

        # Attempt to delete the sensor.
        cur = conn.execute("DELETE FROM SENSORS WHERE ID = ?", (sensor_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "Sensor not found"}), 404

        conn.commit()
        return jsonify({"message": "Sensor deleted"})

    except sqlite3.Error:
        conn.rollback()
        current_app.logger.exception("Failed to delete sensor %s", sensor_id)
        return jsonify({"error": "Database error"}), 500

    finally:
        conn.close()

########################################################################
