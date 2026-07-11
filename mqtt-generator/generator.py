import json
import os
import random
import time

import paho.mqtt.client as mqtt


MQTT_HOST = os.getenv("MQTT_HOST", "mqtt")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
PUBLISH_INTERVAL = int(os.getenv("PUBLISH_INTERVAL", "5"))


vehicles = [
    {
        "vehicle_id": "1",
        "vehicle_type": "tractor",
        "fuel_type": "diesel",
        "gps_lat": 55.7558,
        "gps_lon": 37.6173,
        "fuel_level_pct": 85.0,
        "engine_hours": 1234.5,
    },
    {
        "vehicle_id": "2",
        "vehicle_type": "tractor",
        "fuel_type": "diesel",
        "gps_lat": 55.7510,
        "gps_lon": 37.6200,
        "fuel_level_pct": 64.0,
        "engine_hours": 840.2,
    },
    {
        "vehicle_id": "12",
        "vehicle_type": "robot",
        "fuel_type": "electric",
        "gps_lat": 55.7489,
        "gps_lon": 37.6087,
        "battery_soc_pct": 90.0,
    },
]


def create_diesel_metrics(vehicle):
    vehicle["gps_lat"] += random.uniform(-0.0003, 0.0003)
    vehicle["gps_lon"] += random.uniform(-0.0003, 0.0003)
    vehicle["fuel_level_pct"] = max(
        0,
        vehicle["fuel_level_pct"] - random.uniform(0.01, 0.08),
    )
    vehicle["engine_hours"] += PUBLISH_INTERVAL / 3600

    return {
        "gps_lat": round(vehicle["gps_lat"], 6),
        "gps_lon": round(vehicle["gps_lon"], 6),
        "gps_alt": round(random.uniform(15, 20), 1),
        "speed_kmh": round(random.uniform(0, 35), 1),
        "engine_status": "on",
        "engine_rpm": random.randint(900, 2200),
        "fuel_level_pct": round(vehicle["fuel_level_pct"], 1),
        "temp_c": round(random.uniform(65, 88), 1),
        "oil_pressure_bar": round(random.uniform(1.8, 3.2), 1),
        "engine_hours": round(vehicle["engine_hours"], 2),
    }


def create_electric_metrics(vehicle):
    vehicle["gps_lat"] += random.uniform(-0.0003, 0.0003)
    vehicle["gps_lon"] += random.uniform(-0.0003, 0.0003)
    vehicle["battery_soc_pct"] = max(
        0,
        vehicle["battery_soc_pct"] - random.uniform(0.01, 0.06),
    )

    rtk_status = random.choices(
        ["fix", "float", "none"],
        weights=[80, 15, 5],
        k=1,
    )[0]

    return {
        "gps_lat": round(vehicle["gps_lat"], 6),
        "gps_lon": round(vehicle["gps_lon"], 6),
        "gps_alt": round(random.uniform(15, 20), 1),
        "speed_kmh": round(random.uniform(0, 18), 1),
        "engine_status": "on",
        "battery_soc_pct": round(vehicle["battery_soc_pct"], 1),
        "battery_temp_c": round(random.uniform(25, 42), 1),
        "current_a": round(random.uniform(20, 130), 1),
        "voltage_v": round(random.uniform(47, 53), 1),
        "mode": random.choice(
            ["idle", "human", "teleop", "supervis", "autonom"]
        ),
        "mission_status": random.choice(
            ["none", "pause", "run", "complete"]
        ),
        "mission_id": "11",
        "estop_status": "off",
        "rtk_status": rtk_status,
        "steering_angle_deg": round(random.uniform(-30, 30), 1),
        "temp_cpu_c": round(random.uniform(45, 82), 1),
        "lte_rssi": random.randint(-95, -55),
    }


def create_payload(vehicle):
    if vehicle["fuel_type"] == "diesel":
        metrics = create_diesel_metrics(vehicle)
    else:
        metrics = create_electric_metrics(vehicle)

    return {
        "schema_version": 1,
        "vehicle_id": vehicle["vehicle_id"],
        "vehicle_type": vehicle["vehicle_type"],
        "fuel_type": vehicle["fuel_type"],
        "timestamp": int(time.time() * 1000),
        "metrics": metrics,
        "events": [],
    }


def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="vehicle-telemetry-generator",
    )

    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, 60)
            break
        except OSError as error:
            print(f"MQTT broker is unavailable: {error}", flush=True)
            time.sleep(5)

    client.loop_start()

    print("Telemetry generator started", flush=True)

    try:
        while True:
            for vehicle in vehicles:
                payload = create_payload(vehicle)

                topic = (
                    f"{vehicle['vehicle_type']}/"
                    f"{vehicle['fuel_type']}/"
                    f"{vehicle['vehicle_id']}/telemetry"
                )

                result = client.publish(
                    topic,
                    json.dumps(payload),
                    qos=0,
                )

                result.wait_for_publish()

                print(
                    f"Published telemetry to {topic}: "
                    f"speed={payload['metrics']['speed_kmh']}",
                    flush=True,
                )

            time.sleep(PUBLISH_INTERVAL)

    except KeyboardInterrupt:
        print("Generator stopped", flush=True)

    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()