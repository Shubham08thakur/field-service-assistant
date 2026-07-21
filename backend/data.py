"""
In-memory store for work orders, loaded once from data/work_orders.json.
Mutations (status changes, notes, escalations) live only in this process's
memory -- fine for a take-home demo. A real system would back this with a DB.
"""

import json
from pathlib import Path
from threading import Lock

DATA_PATH = Path(__file__).parent / "data" / "work_orders.json"

_lock = Lock()

with open(DATA_PATH, encoding="utf-8") as f:
    _raw = json.load(f)

CURRENT_USER = _raw["currentUser"]

# Index work orders by id for O(1) lookup.
_WORK_ORDERS: dict[str, dict] = {wo["id"]: wo for wo in _raw["workOrders"]}


def get_work_order(wo_id: str) -> dict | None:
    return _WORK_ORDERS.get(wo_id)


def list_work_orders_for(tech_id: str) -> list[dict]:
    return [wo for wo in _WORK_ORDERS.values() if wo["assignedTech"] == tech_id]


def update_work_order(wo_id: str, **fields) -> dict:
    with _lock:
        wo = _WORK_ORDERS[wo_id]
        wo.update(fields)
        return wo


def append_note(wo_id: str, note: str) -> dict:
    with _lock:
        wo = _WORK_ORDERS[wo_id]
        wo.setdefault("notes", []).append(note)
        return wo


def append_escalation(wo_id: str, reason: str) -> dict:
    with _lock:
        wo = _WORK_ORDERS[wo_id]
        wo.setdefault("escalations", []).append(reason)
        wo["status"] = wo.get("status")  # status unchanged by escalation itself
        return wo
