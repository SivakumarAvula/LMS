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
            "label": "Application ID",
            "fieldname": "application_id",
            "fieldtype": "Link",
            "options": "Leave Application Details",
            "width": 140
        },
        {
            "label": "Application Date",
            "fieldname": "application_date",
            "fieldtype": "Date",
            "width": 130
        },
        {
            "label": "Employee ID",
            "fieldname": "employee_id",
            "fieldtype": "Link",
            "options": "Employee Details",
            "width": 120
        },
        {
            "label": "Employee Name",
            "fieldname": "full_name",
            "fieldtype": "Data",
            "width": 160
        },
        {
            "label": "Department",
            "fieldname": "department",
            "fieldtype": "Data",
            "width": 130
        },
        {
            "label": "Leave Type",
            "fieldname": "leave_type_name",
            "fieldtype": "Link",
            "options": "Leave Type Details",
            "width": 140
        },
        {
            "label": "From Date",
            "fieldname": "from_date",
            "fieldtype": "Date",
            "width": 110
        },
        {
            "label": "To Date",
            "fieldname": "to_date",
            "fieldtype": "Date",
            "width": 110
        },
        {
            "label": "Total Days",
            "fieldname": "total_days",
            "fieldtype": "Float",
            "width": 100
        },
        {
            "label": "Status",
            "fieldname": "status",
            "fieldtype": "Data",
            "width": 110
        },
        {
            "label": "Reviewed By",
            "fieldname": "reviewed_by",
            "fieldtype": "Data",
            "width": 160
        },
        {
            "label": "Reason",
            "fieldname": "reason",
            "fieldtype": "Data",
            "width": 200
        }
    ]


# ─────────────────────────────────────────
# Data
# ─────────────────────────────────────────
def get_data(filters):
    conditions = get_conditions(filters)

    records = frappe.db.sql(f"""
        SELECT
            la.application_id,
            la.application_date,
            la.employee_id,
            la.full_name,
            la.department,
            la.leave_type_name,
            la.from_date,
            la.to_date,
            la.total_days,
            la.status,
            la.reviewed_by,
            la.reason
        FROM
            `tabLeave Application Details` la
        WHERE
            1=1
            {conditions}
        ORDER BY
            la.application_date DESC,
            la.employee_id
    """, filters, as_dict=True)

    return records


# ─────────────────────────────────────────
# Conditions
# ─────────────────────────────────────────
def get_conditions(filters):
    conditions = ""

    if filters.get("employee_id"):
        conditions += " AND la.employee_id = %(employee_id)s"

    if filters.get("department"):
        conditions += " AND la.department = %(department)s"

    if filters.get("leave_type_name"):
        conditions += " AND la.leave_type_name = %(leave_type_name)s"

    if filters.get("status"):
        conditions += " AND la.status = %(status)s"

    if filters.get("from_date"):
        conditions += " AND la.from_date >= %(from_date)s"

    if filters.get("to_date"):
        conditions += " AND la.to_date <= %(to_date)s"

    return conditions


# ─────────────────────────────────────────
# Chart
# ─────────────────────────────────────────
def get_chart(data):
    if not data:
        return None

    status_counts = {
        "Pending":   0,
        "Approved":  0,
        "Rejected":  0,
        "Cancelled": 0
    }

    for row in data:
        status = row.status or "Pending"
        if status in status_counts:
            status_counts[status] += 1

    return {
        "data": {
            "labels": list(status_counts.keys()),
            "datasets": [
                {
                    "name": "Applications",
                    "values": list(status_counts.values())
                }
            ]
        },
        "type": "donut",
        "colors": ["#F39C12", "#28C76F", "#FF6B6B", "#95A5A6"]
    }


# ─────────────────────────────────────────
# Summary Cards
# ─────────────────────────────────────────
def get_summary(data):
    if not data:
        return []

    total     = len(data)
    pending   = sum(1 for r in data if r.status == "Pending")
    approved  = sum(1 for r in data if r.status == "Approved")
    rejected  = sum(1 for r in data if r.status == "Rejected")
    total_days = sum(r.total_days or 0 for r in data if r.status == "Approved")

    return [
        {
            "value": total,
            "label": "Total Applications",
            "datatype": "Int",
            "indicator": "blue"
        },
        {
            "value": pending,
            "label": "Pending",
            "datatype": "Int",
            "indicator": "orange"
        },
        {
            "value": approved,
            "label": "Approved",
            "datatype": "Int",
            "indicator": "green"
        },
        {
            "value": rejected,
            "label": "Rejected",
            "datatype": "Int",
            "indicator": "red"
        },
        {
            "value": total_days,
            "label": "Total Approved Days",
            "datatype": "Float",
            "indicator": "green"
        }
    ]