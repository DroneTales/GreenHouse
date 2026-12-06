import const
import db
import settings

import math
import paho.mqtt.client as mqtt
import sqlite3
import sys
import time

########################################################################
# MQTT topic definitions.

# Topic for receiving battery capacity data.
MQTT_TOPIC_BATTERY_CAPACITY     = "greenhouse/battery"
# Topic for receiving battery voltage data.
MQTT_TOPIC_BATTERY_VOLTAGE      = "greenhouse/battery/voltage"

# Template topic for temperature sensors; %u will be replaced by
# sensor index.
MQTT_TOPIC_TEMPERATURE_SENSOR   = "greenhouse/sensors/%u"

# Delay between MQTT (re)connection attempts, in seconds.
RECONNECT_MIN_DELAY             = 1
RECONNECT_MAX_DELAY             = 60

########################################################################


def on_connect(client, userdata, flags, reason_code, properties):
    """
    Callback executed when the MQTT client connects (or fails to
    connect) to the broker.

    Args:
        client:     MQTT client instance
        userdata:   user-defined data passed to the client
        flags:      connection flags
        reason_code: integer result code (0 = success)
        properties: MQTT v5 properties (may be None)
    """

    # If connection was successful, subscribe to all needed topics.
    if reason_code == 0:
        # Subscribe to each possible temperature sensor topic.
        for i in range(const.SENSORS_MAX_NUMBER):
            client.subscribe(MQTT_TOPIC_TEMPERATURE_SENSOR % i, settings.MQTT_QOS)
        
        # Subscribe to battery capacity topic.
        client.subscribe(MQTT_TOPIC_BATTERY_CAPACITY, settings.MQTT_QOS)
        # Subscribe to battery voltage topic.
        client.subscribe(MQTT_TOPIC_BATTERY_VOLTAGE, settings.MQTT_QOS)


def on_message(client, userdata, msg):
    """
    Callback executed when a message is received on a subscribed topic.

    Args:
        client:   MQTT client instance
        userdata: user-defined data
        msg:      MQTTMessage object with topic, payload, qos, retain, etc.
    """

    # Default data type indicates "undefined" if topic not recognised.
    dataType = const.DATA_TYPE_UNDEFINED

    # Determine the sensor/data type based on the received topic.
    if (msg.topic == MQTT_TOPIC_BATTERY_CAPACITY):
        dataType = const.DATA_TYPE_BATTERY_CAPACITY
    elif (msg.topic == MQTT_TOPIC_BATTERY_VOLTAGE):
        dataType = const.DATA_TYPE_BATTERY_VOLTAGE
    else:
        # Check if message belongs to a temperature sensor.
        for i in range(const.SENSORS_MAX_NUMBER):
            topicName = MQTT_TOPIC_TEMPERATURE_SENSOR % i
            if (msg.topic == topicName):
                # Sensor ID = base temperature constant + sensor index.
                dataType = const.DATA_TYPE_TEMPERATURE_SENSOR + i
                break
    
    # Only store data if we have a valid data type.
    if (dataType == const.DATA_TYPE_UNDEFINED):
        return

    # Decode and convert the payload. Anything we cannot parse is treated as
    # a lost measurement, exactly like NaN: see below.
    try:
        value = float(msg.payload.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as Error:
        print(f"logger: bad payload on {msg.topic!r}: {msg.payload!r} "
              f"({Error})", file=sys.stderr)
        value = None

    # SQLite cannot store NaN: a bound float("nan") silently becomes NULL.
    # The row is kept on purpose so a lost measurement stays visible as a
    # gap in the chart instead of disappearing without a trace. Infinities
    # are handled the same way.
    if ((value is not None) and (not math.isfinite(value))):
        value = None

    # Insert using bound parameters: the payload is data, never SQL.
    connection = None
    try:
        connection = db.connect(timeout=5)
        connection.execute(
            "insert into MQTT_DATA(SENSOR_ID, VALUE) values(?, ?)",
            (dataType, value))
        connection.commit()

    except sqlite3.IntegrityError as Error:
        # The sensor is not registered in SENSORS, so the foreign key rejects
        # the row. The measurement is deliberately ignored; the user can add
        # the sensor on the sensors page and the next measurements will be
        # stored.
        print(f"logger: ignoring data for unknown sensor {dataType}: {Error}",
              file=sys.stderr)

    except sqlite3.Error as Error:
        # A database problem must not kill the whole logger.
        print(f"logger: database error: {Error}", file=sys.stderr)

    finally:
        if (connection is not None):
            connection.close()


def run_mqtt_client():
    """
    Initialise the MQTT client, register callbacks, connect to the broker,
    and start a blocking network loop to receive messages indefinitely.
    """

    # Create client instance using callback API version 2. A clean session
    # means the broker does not keep subscriptions between reconnects.
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        settings.MQTT_CLIENT_ID,
        clean_session=True)
    # Set username and password for broker authentication.
    client.username_pw_set(settings.MQTT_USER_NAME, settings.MQTT_PASSWORD)

    # Assign the callback functions.
    client.on_connect = on_connect
    client.on_message = on_message

    # Let the network loop grow its own reconnect delay between attempts.
    client.reconnect_delay_set(RECONNECT_MIN_DELAY, RECONNECT_MAX_DELAY)

    try:
        while True:
            try:
                # Connect to the MQTT broker.
                client.connect(settings.MQTT_SERVER, settings.MQTT_PORT, 60)
                # Start the network loop; this call blocks and processes
                # messages until the connection is lost.
                client.loop_forever()
                # loop_forever returned without an error; avoid a tight loop.
                time.sleep(RECONNECT_MIN_DELAY)

            except KeyboardInterrupt:
                # Gracefully leave on Ctrl+C.
                break

            except Exception as Error:
                # The broker is unreachable or a callback raised an error.
                # Wait and retry instead of exiting: a clean exit (code 0)
                # would leave the systemd service stopped, because its unit
                # is configured with Restart=on-failure.
                print(f"logger: MQTT failure ({Error}); retrying in "
                      f"{RECONNECT_MIN_DELAY}s", file=sys.stderr)
                time.sleep(RECONNECT_MIN_DELAY)

    finally:
        try:
            client.disconnect()
        except Exception:
            pass


if __name__ == "__main__":
    # Ensure the database and required tables exist before starting the client.
    db.create_database()
    # Launch the MQTT client (will run until interrupted).
    run_mqtt_client()
