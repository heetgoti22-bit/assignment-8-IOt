import json
import socket
from typing import Optional, List

import psycopg2


HOST = "0.0.0.0"
PORT = 5050

HOUSE_A_NAME = "House_A"
HOUSE_B_NAME = "House_B"

# Replace these with your real database URLs before running locally.
HOUSE_A_DB_URL = "postgresql://neondb_owner:npg_u7nhxHK4qVts@ep-little-bonus-annvuxej-pooler.c-6.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
HOUSE_B_DB_URL = "postgresql://neondb_owner:npg_MF4j7ObGZLoV@ep-weathered-waterfall-amcurm91-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

Q1 = "What is the average moisture inside our kitchen fridges in the past hours, week and month?"
Q2 = "What is the average water consumption per cycle across our smart dishwashers in the past hour, week and month?"
Q3 = "Which house consumed more electricity in the past 24 hours, and by how much?"

SUPPORTED_QUERIES = {Q1, Q2, Q3}


def get_connection(db_url: str):
    return psycopg2.connect(db_url)


def safe_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def extract_current_value(payload) -> Optional[float]:
    if not isinstance(payload, dict):
        return None

    if "Ammeter" in payload:
        return safe_float(payload["Ammeter"])

    if "Ammeter_dishwasher" in payload:
        return safe_float(payload["Ammeter_dishwasher"])

    return None


def extract_moisture_value(payload) -> Optional[float]:
    if not isinstance(payload, dict):
        return None

    if "Moisture" in payload:
        return safe_float(payload["Moisture"])

    return None


def extract_water_value(payload) -> Optional[float]:
    if not isinstance(payload, dict):
        return None

    if "Water_dishwasher" in payload:
        return safe_float(payload["Water_dishwasher"])

    return None


def fetch_payloads(db_url: str, limit: int = 500):
    query = """
        SELECT time, topic, payload
        FROM sensor_data_virtual
        ORDER BY time DESC
        LIMIT %s;
    """
    with get_connection(db_url) as conn:
        with conn.cursor() as cur:
            cur.execute(query, (limit,))
            return cur.fetchall()


def fetch_electricity_values(db_url: str, hours_back: int = 24) -> List[float]:
    query = """
        SELECT time, topic, payload
        FROM sensor_data_virtual
        WHERE time >= NOW() - (%s || ' hours')::interval
        ORDER BY time DESC;
    """
    values: List[float] = []

    with get_connection(db_url) as conn:
        with conn.cursor() as cur:
            cur.execute(query, (hours_back,))
            rows = cur.fetchall()

    for _, _, payload in rows:
        payload_num = extract_current_value(payload)
        if payload_num is not None:
            values.append(payload_num)

    return values


def get_moisture_values(db_url: str, limit: int = 500) -> List[float]:
    rows = fetch_payloads(db_url, limit)
    values: List[float] = []

    for _, _, payload in rows:
        value = extract_moisture_value(payload)
        if value is not None:
            values.append(value)

    return values


def get_water_values(db_url: str, limit: int = 500) -> List[float]:
    rows = fetch_payloads(db_url, limit)
    values: List[float] = []

    for _, _, payload in rows:
        value = extract_water_value(payload)
        if value is not None:
            values.append(value)

    return values


def avg_or_none(values: List[float]) -> Optional[float]:
    if not values:
        return None
    return sum(values) / len(values)


def moisture_answer():
    a_vals = get_moisture_values(HOUSE_A_DB_URL, 500)
    b_vals = get_moisture_values(HOUSE_B_DB_URL, 500)
    all_vals = a_vals + b_vals

    avg_val = avg_or_none(all_vals)

    return {
        "query": Q1,
        "house_a_samples": len(a_vals),
        "house_b_samples": len(b_vals),
        "average_moisture": round(avg_val, 2) if avg_val is not None else None,
        "unit": "%",
        "message": "Average fridge moisture calculated from both houses."
    }


def water_answer():
    a_vals = get_water_values(HOUSE_A_DB_URL, 500)
    b_vals = get_water_values(HOUSE_B_DB_URL, 500)
    all_vals = a_vals + b_vals

    avg_val = avg_or_none(all_vals)

    return {
        "query": Q2,
        "house_a_samples": len(a_vals),
        "house_b_samples": len(b_vals),
        "average_water_usage": round(avg_val, 2) if avg_val is not None else None,
        "unit": "liters",
        "message": "Average dishwasher water usage calculated from both houses."
    }


def electricity_answer():
    house_a_values = fetch_electricity_values(HOUSE_A_DB_URL, 24)
    house_b_values = fetch_electricity_values(HOUSE_B_DB_URL, 24)

    sum_a = sum(house_a_values)
    sum_b = sum(house_b_values)

    if sum_a > sum_b:
        winner = HOUSE_A_NAME
        diff = sum_a - sum_b
    elif sum_b > sum_a:
        winner = HOUSE_B_NAME
        diff = sum_b - sum_a
    else:
        winner = "Neither house"
        diff = 0.0

    return {
        "query": Q3,
        "house_a_samples": len(house_a_values),
        "house_b_samples": len(house_b_values),
        "house_a_total_current": round(sum_a, 4),
        "house_b_total_current": round(sum_b, 4),
        "higher_consumption_house": winner,
        "difference": round(diff, 4),
        "unit": "A",
        "message": "Electricity comparison over the past 24 hours completed."
    }


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen(5)
        print(f"Server listening on {HOST}:{PORT}")

        while True:
            client_socket, address = server_socket.accept()
            with client_socket:
                print(f"Connected by {address}")
                data = client_socket.recv(4096).decode().strip()

                if data not in SUPPORTED_QUERIES:
                    response = "Sorry, this query cannot be processed. Please try one of the supported queries."
                    client_socket.sendall(response.encode())
                    continue

                try:
                    if data == Q1:
                        response_data = moisture_answer()
                    elif data == Q2:
                        response_data = water_answer()
                    elif data == Q3:
                        response_data = electricity_answer()
                    else:
                        response_data = {
                            "query": data,
                            "message": "Unsupported query."
                        }

                    client_socket.sendall(json.dumps(response_data, default=str).encode())

                except Exception as e:
                    error_msg = f"Server error: {e}"
                    client_socket.sendall(error_msg.encode())


if __name__ == "__main__":
    main()