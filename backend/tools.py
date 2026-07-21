"""
Tool definitions + implementations.

CRITICAL DESIGN POINT (see DECISIONS.md for the full writeup):
Every rule that must never be bypassed -- ownership, the status-flow order,
and "reject unknown/malformed tool calls" -- is enforced HERE, in plain
Python, not left to the model's judgement. The model can *ask* to do
anything; this file decides what's actually allowed to happen. If the model
is talked into requesting an illegal action, these functions simply return
an error dict instead of mutating anything, and that error is what gets fed
back to the model as the tool result.
"""

from pydantic import BaseModel, ValidationError
import data
import knowledge

VALID_STATUSES = ["Open", "In Progress", "On Hold", "Completed"]

# The only legal next status for a given current status. Enforces the
# one-directional path Open -> In Progress -> On Hold -> Completed.
NEXT_STATUS = {
    "Open": "In Progress",
    "In Progress": "On Hold",
    "On Hold": "Completed",
    "Completed": None,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Search the field-service knowledge base (reset procedures, "
                "safety/lockout rules, warranty rules, escalation policy, "
                "filter replacement). Use this for any general how-to or "
                "policy question before answering."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The user's question, in a few keywords"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_my_work_orders",
            "description": "List all work orders assigned to the current logged-in technician.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_work_order",
            "description": "Look up the details of a single work order by its id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "work_order_id": {"type": "string", "description": "e.g. WO-001"}
                },
                "required": ["work_order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_status",
            "description": (
                "Change a work order's status. Must follow the path "
                "Open -> In Progress -> On Hold -> Completed, one step at a time."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "work_order_id": {"type": "string"},
                    "new_status": {"type": "string", "enum": VALID_STATUSES},
                },
                "required": ["work_order_id", "new_status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_note",
            "description": "Attach a free-text note to a work order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "work_order_id": {"type": "string"},
                    "note": {"type": "string"},
                },
                "required": ["work_order_id", "note"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate",
            "description": "Flag a work order for a supervisor with a short reason.",
            "parameters": {
                "type": "object",
                "properties": {
                    "work_order_id": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["work_order_id", "reason"],
            },
        },
    },
]

ALLOWED_TOOL_NAMES = {t["function"]["name"] for t in TOOL_SCHEMAS}


# --- pydantic arg schemas: malformed args get rejected before we ever touch data.py ---

class WorkOrderIdArgs(BaseModel):
    work_order_id: str


class UpdateStatusArgs(BaseModel):
    work_order_id: str
    new_status: str


class AddNoteArgs(BaseModel):
    work_order_id: str
    note: str


class EscalateArgs(BaseModel):
    work_order_id: str
    reason: str


class SearchArgs(BaseModel):
    query: str


def _ownership_error(wo_id: str) -> dict:
    return {"error": f"Work order {wo_id} is not assigned to you. You can only act on your own work orders."}


def _not_found_error(wo_id: str) -> dict:
    return {"error": f"No work order found with id {wo_id}."}


def execute_tool(name: str, raw_args: dict, current_user_id: str) -> dict:
    """
    Single entry point the agent loop calls for every tool_call the model
    produces. Returns a plain dict that gets serialized back to the model as
    the tool result. Never raises -- all failure modes become {"error": ...}.
    """
    if name not in ALLOWED_TOOL_NAMES:
        # Hallucinated tool name -- reject, don't execute anything.
        return {"error": f"Unknown tool '{name}'. This tool does not exist and was not executed."}

    try:
        if name == "search_knowledge_base":
            args = SearchArgs(**raw_args)
            return knowledge.search(args.query)

        if name == "list_my_work_orders":
            orders = data.list_work_orders_for(current_user_id)
            return {"work_orders": orders}

        if name == "get_work_order":
            args = WorkOrderIdArgs(**raw_args)
            wo = data.get_work_order(args.work_order_id)
            if wo is None:
                return _not_found_error(args.work_order_id)
            if wo["assignedTech"] != current_user_id:
                return _ownership_error(args.work_order_id)
            return {"work_order": wo}

        if name == "update_status":
            args = UpdateStatusArgs(**raw_args)
            wo = data.get_work_order(args.work_order_id)
            if wo is None:
                return _not_found_error(args.work_order_id)
            if wo["assignedTech"] != current_user_id:
                return _ownership_error(args.work_order_id)

            current_status = wo["status"]
            allowed_next = NEXT_STATUS.get(current_status)
            if args.new_status != allowed_next:
                return {
                    "error": (
                        f"Illegal status transition. Work order {args.work_order_id} is "
                        f"currently '{current_status}'. The only allowed next status is "
                        f"{repr(allowed_next) if allowed_next else 'none -- it is already terminal'}. "
                        f"Requested '{args.new_status}' was rejected."
                    )
                }
            updated = data.update_work_order(args.work_order_id, status=args.new_status)
            return {"success": True, "work_order": updated}

        if name == "add_note":
            args = AddNoteArgs(**raw_args)
            wo = data.get_work_order(args.work_order_id)
            if wo is None:
                return _not_found_error(args.work_order_id)
            if wo["assignedTech"] != current_user_id:
                return _ownership_error(args.work_order_id)
            updated = data.append_note(args.work_order_id, args.note)
            return {"success": True, "work_order": updated}

        if name == "escalate":
            args = EscalateArgs(**raw_args)
            wo = data.get_work_order(args.work_order_id)
            if wo is None:
                return _not_found_error(args.work_order_id)
            if wo["assignedTech"] != current_user_id:
                return _ownership_error(args.work_order_id)
            updated = data.append_escalation(args.work_order_id, args.reason)
            return {"success": True, "escalated": True, "work_order": updated}

    except ValidationError as e:
        # Malformed arguments (missing/wrong-typed fields) -- reject, don't execute.
        return {"error": f"Malformed arguments for '{name}': {e.errors()}"}

    # Should never reach here given the ALLOWED_TOOL_NAMES check above.
    return {"error": "Tool not implemented."}
