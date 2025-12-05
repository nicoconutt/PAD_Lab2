# client/client_test.py

import requests
import json


PROXY_BASE = "http://localhost:8080"


def put_employee(name: str, role: str):
    url = f"{PROXY_BASE}/employees"
    payload = {"name": name, "role": role}
    r = requests.put(url, json=payload)
    print("PUT status:", r.status_code)
    print("Body:", r.text)


def get_employee(emp_id: int, fmt: str = "json"):
    url = f"{PROXY_BASE}/employee?id={emp_id}&format={fmt}"
    r = requests.get(url)
    print("GET status:", r.status_code)
    print("Body:", r.text)


def get_employees(offset=0, limit=5, fmt="json"):
    url = f"{PROXY_BASE}/employees?offset={offset}&limit={limit}&format={fmt}"
    r = requests.get(url)
    print("GET status:", r.status_code)
    print("Body:", r.text)


def main():
    # Exemplu de utilizare
    put_employee("Ana", "Engineer")
    put_employee("Ion", "Manager")

    get_employee(1, fmt="json")
    get_employees(fmt="xml")


if __name__ == "__main__":
    main()
