import frappe
from frappe.model.document import Document

class LeaveBalance(Document):

    def validate(self):
        self.fetch_employee_details()
        self.validate_duplicate_leave_type()
        self.validate_maternity_leave()
        self.calculate_remaining()

    def calculate_remaining(self):
        total = self.total_leaves or 0
        used = self.used_leave or 0
        if used > total:
            frappe.throw(f"Used leaves ({used}) cannot exceed Total leaves ({total}) for {self.leave_type_name}")
        self.remaining_leaves = total - used

    def fetch_employee_details(self):
        if self.employee_id:
            emp = frappe.db.get_value(
                "Employee Details",
                self.employee_id,
                ["full_name", "department"],
                as_dict=True
            )
            if emp:
                self.full_name = emp.full_name
                self.department = emp.department

    def validate_duplicate_leave_type(self):
        if not self.employee_id or not self.leave_type_name:
            return

        filters = {
            "employee_id": self.employee_id,
            "leave_type_name": self.leave_type_name,
        }

        # Exclude current doc when editing (not new)
        if not self.is_new():
            filters["name"] = ["!=", self.name]

        existing = frappe.db.exists("Leave Balance", filters)

        if existing:
            frappe.throw(
                title="Duplicate Leave Type",
                msg=f"<b>{self.leave_type_name}</b> has already been assigned to employee "
                    f"<b>{self.full_name or self.employee_id}</b>. "
                    f"Please update the existing record instead of creating a new one."
            )

    def validate_maternity_leave(self):
        if not self.leave_type_name or not self.employee_id:
            return

        # Check if this is a maternity leave type
        if "maternity" not in self.leave_type_name.lower():
            return

        gender = frappe.db.get_value("Employee Details", self.employee_id, "gender")

        if gender and gender.lower() != "female":
            frappe.throw(
                title="Maternity Leave Not Applicable",
                msg=f"Maternity leave is applicable only for <b>Female</b> employees. "
                    f"<b>{self.full_name or self.employee_id}</b> is registered as <b>{gender}</b>."
            )