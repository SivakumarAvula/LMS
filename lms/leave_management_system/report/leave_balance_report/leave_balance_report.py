# Copyright (c) 2026, sivakumar Avula and contributors
# For license information, please see license.txt

# import frappe


def execute(filters=None):
	columns, data = [], []
	return columns, data
import frappe


def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    chart = get_chart(data)
    summary = get_summary(data)
    return columns, data, None, chart, summary


# ─────────────────────────────────────────
# Columns
# ─────────────────────────────────────────
def get_columns():
    return [
        {
            "label": "Employee ID",
            "fieldname": "employee_id",
            "fieldtype": "Link",
            "options": "Employee Details",
            "width": 130
        },
        {
            "label": "Employee Name",
            "fieldname": "full_name",
            "fieldtype": "Data",
            "width": 180
        },
        {
            "label": "Department",
            "fieldname": "department",
            "fieldtype": "Data",
            "width": 150
        },
        {
            "label": "Employee Type",
            "fieldname": "employee_type",
            "fieldtype": "Data",
            "width": 120
        },
        {
            "label": "Leave Type",
            "fieldname": "leave_type_name",
            "fieldtype": "Link",
            "options": "Leave Type Details",
            "width": 150
        },
        {
            "label": "Total Leaves",
            "fieldname": "total_leaves",
            "fieldtype": "Float",
            "width": 120
        },
        {
            "label": "Used Leaves",
            "fieldname": "used_leave",
            "fieldtype": "Float",
            "width": 120
        },
        {
            "label": "Remaining Leaves",
            "fieldname": "remaining_leaves",
            "fieldtype": "Float",
            "width": 140
        },
        {
            "label": "Year",
            "fieldname": "year",
            "fieldtype": "Int",
            "width": 80
        },
        {
            "label": "Status",
            "fieldname": "balance_status",
            "fieldtype": "Data",
            "width": 120
        }
    ]


# ─────────────────────────────────────────
# Data
# ─────────────────────────────────────────
def get_data(filters):
    conditions = get_conditions(filters)

    records = frappe.db.sql(f"""
        SELECT
            lb.employee_id,
            lb.full_name,
            lb.department,
            lb.employee_type,
            lb.leave_type_name,
            lb.total_leaves,
            lb.used_leave,
            lb.remaining_leaves,
            lb.year
        FROM
            `tabLeave Balance` lb
        WHERE
            1=1
            {conditions}
        ORDER BY
            lb.department,
            lb.full_name,
            lb.leave_type_name
    """, filters, as_dict=True)

    data = []
    for row in records:
        # Add status label based on remaining balance
        remaining = row.remaining_leaves or 0
        total = row.total_leaves or 1
        percentage = (remaining / total) * 100

        if remaining == 0:
            row["balance_status"] = "🔴 Exhausted"
        elif percentage <= 25:
            row["balance_status"] = "🟠 Low"
        elif percentage <= 50:
            row["balance_status"] = "🟡 Medium"
        else:
            row["balance_status"] = "🟢 Good"

        data.append(row)

    return data


# ─────────────────────────────────────────
# Conditions
# ─────────────────────────────────────────
def get_conditions(filters):
    conditions = ""

    if filters.get("department"):
        conditions += " AND lb.department = %(department)s"

    if filters.get("employee_id"):
        conditions += " AND lb.employee_id = %(employee_id)s"

    if filters.get("leave_type_name"):
        conditions += " AND lb.leave_type_name = %(leave_type_name)s"

    if filters.get("employee_type"):
        conditions += " AND lb.employee_type = %(employee_type)s"

    if filters.get("year"):
        conditions += " AND lb.year = %(year)s"

    return conditions


# ─────────────────────────────────────────
# Chart
# ─────────────────────────────────────────
def get_chart(data):
    if not data:
        return None

    # Group by leave type — total vs used vs remaining
    leave_type_map = {}
    for row in data:
        lt = row.leave_type_name
        if lt not in leave_type_map:
            leave_type_map[lt] = {
                "total": 0,
                "used": 0,
                "remaining": 0
            }
        leave_type_map[lt]["total"]     += row.total_leaves or 0
        leave_type_map[lt]["used"]      += row.used_leave or 0
        leave_type_map[lt]["remaining"] += row.remaining_leaves or 0

    labels = list(leave_type_map.keys())

    return {
        "data": {
            "labels": labels,
            "datasets": [
                {
                    "name": "Total Leaves",
                    "values": [leave_type_map[lt]["total"] for lt in labels]
                },
                {
                    "name": "Used Leaves",
                    "values": [leave_type_map[lt]["used"] for lt in labels]
                },
                {
                    "name": "Remaining Leaves",
                    "values": [leave_type_map[lt]["remaining"] for lt in labels]
                }
            ]
        },
        "type": "bar",
        "colors": ["#5E64FF", "#FF6B6B", "#28C76F"],
        "barOptions": {
            "stacked": False
        }
    }


# ─────────────────────────────────────────
# Summary Cards
# ─────────────────────────────────────────
def get_summary(data):
    if not data:
        return []

    total_employees = len(set(row.employee_id for row in data))
    total_leaves    = sum(row.total_leaves    or 0 for row in data)
    used_leaves     = sum(row.used_leave      or 0 for row in data)
    remaining       = sum(row.remaining_leaves or 0 for row in data)
    exhausted_count = sum(1 for row in data if (row.remaining_leaves or 0) == 0)

    return [
        {
            "value": total_employees,
            "label": "Total Employees",
            "datatype": "Int",
            "indicator": "blue"
        },
        {
            "value": total_leaves,
            "label": "Total Leaves Allocated",
            "datatype": "Float",
            "indicator": "blue"
        },
        {
            "value": used_leaves,
            "label": "Total Leaves Used",
            "datatype": "Float",
            "indicator": "orange"
        },
        {
            "value": remaining,
            "label": "Total Remaining",
            "datatype": "Float",
            "indicator": "green"
        },
        {
            "value": exhausted_count,
            "label": "Exhausted Balances",
            "datatype": "Int",
            "indicator": "red"
        }
    ]