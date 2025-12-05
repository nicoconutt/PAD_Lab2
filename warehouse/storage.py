# warehouse/storage.py

import threading

# Exemplu simplu de "bază de date" în memorie
# Schema: employee = {"id": int, "name": str, "role": str}
_EMPLOYEES = {}
_NEXT_ID = 1
_LOCK = threading.Lock()


def add_employee(data: dict) -> dict:
    """
    Adaugă un angajat nou. Dacă data nu are id, generăm noi.
    """
    global _NEXT_ID
    with _LOCK:
        emp_id = data.get("id")
        if emp_id is None:
            emp_id = _NEXT_ID
            _NEXT_ID += 1
        data = {
            "id": int(emp_id),
            "name": data.get("name", ""),
            "role": data.get("role", ""),
        }
        _EMPLOYEES[emp_id] = data
        return dict(_EMPLOYEES[emp_id])


def update_employee(emp_id: int, data: dict) -> dict | None:
    """
    Actualizează un angajat existent. Returnează noua versiune sau None dacă nu există.
    """
    with _LOCK:
        if emp_id not in _EMPLOYEES:
            return None
        current = _EMPLOYEES[emp_id]
        current["name"] = data.get("name", current["name"])
        current["role"] = data.get("role", current["role"])
        return dict(current)


def get_employee(emp_id: int) -> dict | None:
    with _LOCK:
        emp = _EMPLOYEES.get(emp_id)
        return dict(emp) if emp is not None else None


def get_employees(offset: int = 0, limit: int = 10) -> list[dict]:
    with _LOCK:
        all_emps = list(_EMPLOYEES.values())
        sliced = all_emps[offset: offset + limit]
        return [dict(e) for e in sliced]
