import json
import os
import time

import paho.mqtt.client as mqtt
from prometheus_client import Gauge, Counter, start_http_server


MQTT_HOST = os.getenv("MQTT_HOST", "mqtt")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "8000"))

BASE_LABELS = ["vehicle_id", "vehicle_type", "fuel_type"]


# Общие метрики
vehicle_last_seen = Gauge(
    "vehicle_last_seen_timestamp_seconds",
    "Timestamp of the last received telemetry message",
    BASE_LABELS,
)

vehicle_gps_latitude = Gauge(
    "vehicle_gps_latitude",
    "Vehicle GPS latitude",
    BASE_LABELS,
)

vehicle_gps_longitude = Gauge(
    "vehicle_gps_longitude",
    "Vehicle GPS longitude",
    BASE_LABELS,
)

vehicle_gps_altitude = Gauge(
    "vehicle_gps_altitude_meters",
    "Vehicle GPS altitude in meters",
    BASE_LABELS,
)

vehicle_speed = Gauge(
    "vehicle_speed_kmh",
    "Vehicle speed in kilometers per hour",
    BASE_LABELS,
)

vehicle_engine_status = Gauge(
    "vehicle_engine_status",
    "Vehicle engine status",
    BASE_LABELS + ["status"],
)


# Дизельная техника
vehicle_engine_rpm = Gauge(
    "vehicle_engine_rpm",
    "Vehicle engine revolutions per minute",
    BASE_LABELS,
)

vehicle_fuel_level = Gauge(
    "vehicle_fuel_level_percent",
    "Vehicle fuel level in percent",
    BASE_LABELS,
)

vehicle_engine_temperature = Gauge(
    "vehicle_engine_temperature_celsius",
    "Vehicle engine temperature in Celsius",
    BASE_LABELS,
)

vehicle_oil_pressure = Gauge(
    "vehicle_oil_pressure_bar",
    "Vehicle oil pressure in bar",
    BASE_LABELS,
)

vehicle_engine_hours = Gauge(
    "vehicle_engine_hours_total",
    "Vehicle engine operating hours",
    BASE_LABELS,
)


# Электрическая техника
vehicle_battery_soc = Gauge(
    "vehicle_battery_soc_percent",
    "Vehicle battery state of charge in percent",
    BASE_LABELS,
)

vehicle_battery_temperature = Gauge(
    "vehicle_battery_temperature_celsius",
    "Vehicle battery temperature in Celsius",
    BASE_LABELS,
)

vehicle_current = Gauge(
    "vehicle_current_amperes",
    "Vehicle electrical current in amperes",
    BASE_LABELS,
)

vehicle_voltage = Gauge(
    "vehicle_voltage_volts",
    "Vehicle electrical voltage in volts",
    BASE_LABELS,
)


# Роботизированная техника
vehicle_mode = Gauge(
    "vehicle_operation_mode",
    "Vehicle operation mode",
    BASE_LABELS + ["mode"],
)

vehicle_mission_status = Gauge(
    "vehicle_mission_status",
    "Vehicle mission status",
    BASE_LABELS + ["status"],
)

vehicle_mission_id = Gauge(
    "vehicle_mission_info",
    "Vehicle mission information",
    BASE_LABELS + ["mission_id"],
)

vehicle_estop_status = Gauge(
    "vehicle_emergency_stop_status",
    "Vehicle emergency stop status",
    BASE_LABELS + ["status"],
)

vehicle_rtk_status = Gauge(
    "vehicle_rtk_status",
    "Vehicle RTK status",
    BASE_LABELS + ["status"],
)

vehicle_steering_angle = Gauge(
    "vehicle_steering_angle_degrees",
    "Vehicle steering angle in degrees",
    BASE_LABELS,
)

vehicle_cpu_temperature = Gauge(
    "vehicle_cpu_temperature_celsius",
    "Vehicle CPU temperature in Celsius",
    BASE_LABELS,
)

vehicle_lte_rssi = Gauge(
    "vehicle_lte_rssi_dbm",
    "Vehicle LTE signal strength in dBm",
    BASE_LABELS,
)


# События
vehicle_events_total = Counter(
    "vehicle_events_total",
    "Total number of vehicle events",
    BASE_LABELS + ["event_type", "severity", "code"],
)


def set_numeric_metric(metric, metrics, key, labels):
    value = metrics.get(key)

    if value is not None:
        metric.labels(**labels).set(float(value))


def set_enum_metric(metric, labels, label_name, current_value, allowed_values):
    if current_value is None:
        return

    for value in allowed_values:
        enum_labels = labels.copy()
        enum_labels[label_name] = value

        metric.labels(**enum_labels).set(
            1 if current_value == value else 0
        )


def process_events(events, labels):
    for event in events:
        event_labels = labels.copy()
        event_labels.update(
            {
                "event_type": str(event.get("event_type", "unknown")),
                "severity": str(event.get("severity", "unknown")),
                "code": str(event.get("code", "unknown")),
            }
        )

        vehicle_events_total.labels(**event_labels).inc()

        description = event.get("description", "")

        print(
            f"Vehicle event: "
            f"type={event_labels['event_type']} "
            f"severity={event_labels['severity']} "
            f"code={event_labels['code']} "
            f"description={description}",
            flush=True,
        )


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Connected to MQTT broker", flush=True)

        client.subscribe("+/+/+/telemetry")

        print(
            "Subscribed to +/+/+/telemetry",
            flush=True,
        )
    else:
        print(
            f"MQTT connection failed: {reason_code}",
            flush=True,
        )


def on_message(client, userdata, message):
    try:
        payload = json.loads(
            message.payload.decode("utf-8")
        )

        labels = {
            "vehicle_id": str(payload["vehicle_id"]),
            "vehicle_type": str(payload["vehicle_type"]),
            "fuel_type": str(payload["fuel_type"]),
        }

        metrics = payload.get("metrics", {})

        # Общие метрики
        set_numeric_metric(
            vehicle_gps_latitude,
            metrics,
            "gps_lat",
            labels,
        )

        set_numeric_metric(
            vehicle_gps_longitude,
            metrics,
            "gps_lon",
            labels,
        )

        set_numeric_metric(
            vehicle_gps_altitude,
            metrics,
            "gps_alt",
            labels,
        )

        set_numeric_metric(
            vehicle_speed,
            metrics,
            "speed_kmh",
            labels,
        )

        set_enum_metric(
            vehicle_engine_status,
            labels,
            "status",
            metrics.get("engine_status"),
            ["on", "off"],
        )

        # Дизельная техника
        set_numeric_metric(
            vehicle_engine_rpm,
            metrics,
            "engine_rpm",
            labels,
        )

        set_numeric_metric(
            vehicle_fuel_level,
            metrics,
            "fuel_level_pct",
            labels,
        )

        set_numeric_metric(
            vehicle_engine_temperature,
            metrics,
            "temp_c",
            labels,
        )

        set_numeric_metric(
            vehicle_oil_pressure,
            metrics,
            "oil_pressure_bar",
            labels,
        )

        set_numeric_metric(
            vehicle_engine_hours,
            metrics,
            "engine_hours",
            labels,
        )

        # Электрическая техника
        set_numeric_metric(
            vehicle_battery_soc,
            metrics,
            "battery_soc_pct",
            labels,
        )

        set_numeric_metric(
            vehicle_battery_temperature,
            metrics,
            "battery_temp_c",
            labels,
        )

        set_numeric_metric(
            vehicle_current,
            metrics,
            "current_a",
            labels,
        )

        set_numeric_metric(
            vehicle_voltage,
            metrics,
            "voltage_v",
            labels,
        )

        # Роботизированная техника
        set_enum_metric(
            vehicle_mode,
            labels,
            "mode",
            metrics.get("mode"),
            [
                "idle",
                "human",
                "teleop",
                "supervis",
                "autonom",
            ],
        )

        set_enum_metric(
            vehicle_mission_status,
            labels,
            "status",
            metrics.get("mission_status"),
            [
                "none",
                "pause",
                "run",
                "complete",
                "abort",
            ],
        )

        mission_id = metrics.get("mission_id")

        if mission_id is not None:
            mission_labels = labels.copy()
            mission_labels["mission_id"] = str(mission_id)

            vehicle_mission_id.labels(
                **mission_labels
            ).set(1)

        set_enum_metric(
            vehicle_estop_status,
            labels,
            "status",
            metrics.get("estop_status"),
            ["on", "off"],
        )

        set_enum_metric(
            vehicle_rtk_status,
            labels,
            "status",
            metrics.get("rtk_status"),
            ["fix", "float", "none"],
        )

        set_numeric_metric(
            vehicle_steering_angle,
            metrics,
            "steering_angle_deg",
            labels,
        )

        set_numeric_metric(
            vehicle_cpu_temperature,
            metrics,
            "temp_cpu_c",
            labels,
        )

        set_numeric_metric(
            vehicle_lte_rssi,
            metrics,
            "lte_rssi",
            labels,
        )

        # События
        process_events(
            payload.get("events", []),
            labels,
        )

        vehicle_last_seen.labels(
            **labels
        ).set(time.time())

        print(
            f"Processed telemetry: "
            f"{labels['vehicle_type']} "
            f"{labels['vehicle_id']}",
            flush=True,
        )

    except json.JSONDecodeError as error:
        print(
            f"Invalid JSON message: {error}",
            flush=True,
        )

    except KeyError as error:
        print(
            f"Required field is missing: {error}",
            flush=True,
        )

    except (TypeError, ValueError) as error:
        print(
            f"Invalid metric value: {error}",
            flush=True,
        )

    except Exception as error:
        print(
            f"Unexpected processing error: {error}",
            flush=True,
        )


def main():
    start_http_server(METRICS_PORT)

    print(
        f"Metrics endpoint started on port {METRICS_PORT}",
        flush=True,
    )

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="vehicle-mqtt-exporter",
    )

    client.on_connect = on_connect
    client.on_message = on_message

    while True:
        try:
            client.connect(
                MQTT_HOST,
                MQTT_PORT,
                60,
            )

            client.loop_forever()

        except OSError as error:
            print(
                f"MQTT connection error: {error}",
                flush=True,
            )

            time.sleep(5)


if __name__ == "__main__":
    main()