import frappe
from frappe.model.document import Document


class LeaveApplicationDetails(Document):

    def before_insert(self):
        """Auto generate Application ID"""
        if not self.application_id:
            count = frappe.db.count("Leave Application Details")
            year = frappe.utils.now_datetime().year
            self.application_id = f"LA-{year}-{str(count + 1).zfill(3)}"

        if not self.application_date:
            self.application_date = frappe.utils.today()

        if not self.status or self.status == "Draft":
            self.status = "Pending"

    def before_save(self):
        """
        Capture the OLD status from DB before this save overwrites it.
        Store it on self so on_update can compare.
        """
        if self.is_new():
            self._old_status = None
        else:
            self._old_status = frappe.db.get_value(
                "Leave Application Details",
                self.name,
                "status"
            )

    def validate(self):
        """Runs every save — validate fields"""

        # Safe fallback — if before_save was skipped (e.g. via Workflow/submit)
        if not hasattr(self, '_old_status'):
            if self.is_new():
                self._old_status = None
            else:
                self._old_status = frappe.db.get_value(
                    "Leave Application Details",
                    self.name,
                    "status"
                )

        # Auto set reviewed_by when approved or rejected
        if self.status in ["Approved", "Rejected"]:
            if not self.reviewed_by:
                self.reviewed_by = frappe.session.user

        # Validate balance BEFORE approving
        if self.status == "Approved" and self._old_status != "Approved":
            self._validate_balance()

    def on_update(self):
        """
        Runs after every save.
        Guard flag prevents double execution.
        """
        # Guard — prevent double firing
        if getattr(self, "_balance_updated", False):
            return
        self._balance_updated = True

        old_status = getattr(self, "_old_status", None)

        frappe.logger().info(
            f"on_update fired — {self.name} | "
            f"Old: {old_status} | New: {self.status}"
        )

        if self.status == "Approved" and old_status != "Approved":
            self._deduct_leave_balance()

        elif self.status in ["Rejected", "Cancelled"] and old_status == "Approved":
            self._restore_leave_balance()

    # ─────────────────────────────────────────
    # Validate Balance
    # ─────────────────────────────────────────
    def _validate_balance(self):
        if not self.employee_id or not self.leave_type_name:
            return

        # Loss of Pay does not need a balance check
        if self.leave_type_name == "Loss of Pay":
            return

        balance = self._get_balance()

        if not balance:
            frappe.throw(
                f"❌ No Leave Balance record found for "
                f"{self.full_name} — {self.leave_type_name}. "
                f"Please create a Leave Balance record first."
            )

        if (balance.remaining_leaves or 0) < (self.total_days or 0):
            frappe.throw(
                f"❌ Insufficient Leave Balance!\n\n"
                f"Employee     : {self.full_name}\n"
                f"Leave Type   : {self.leave_type_name}\n"
                f"Available    : {balance.remaining_leaves} days\n"
                f"Requested    : {self.total_days} days\n\n"
                f"Please adjust the leave days or contact HR."
            )

    # ─────────────────────────────────────────
    # Deduct Leave Balance
    # ─────────────────────────────────────────
    def _deduct_leave_balance(self):
        if not self.employee_id or not self.leave_type_name:
            return

        # Loss of Pay — no balance record to deduct
        if self.leave_type_name == "Loss of Pay":
            frappe.msgprint(
                f"<b>{self.full_name}</b> — {self.total_days} day(s) "
                f"marked as Loss of Pay. No balance deducted.",
                title="ℹ️ Loss of Pay Approved",
                indicator="orange"
            )
            return

        balance = self._get_balance()

        if not balance:
            frappe.log_error(
                f"Leave Balance not found for "
                f"{self.full_name} - {self.leave_type_name}",
                "Leave Deduction Failed"
            )
            frappe.msgprint(
                f"Could not find Leave Balance record for "
                f"<b>{self.full_name}</b> — <b>{self.leave_type_name}</b>. "
                f"Please create one.",
                title="⚠️ Balance Not Found",
                indicator="red"
            )
            return

        old_used      = balance.used_leave or 0
        old_remaining = balance.remaining_leaves or 0
        new_used      = old_used + (self.total_days or 0)
        new_remaining = old_remaining - (self.total_days or 0)

        frappe.db.set_value(
            "Leave Balance",
            balance.name,
            {
                "used_leave":       new_used,
                "remaining_leaves": new_remaining
            }
        )
        frappe.db.commit()

        frappe.logger().info(
            f"✅ Balance Deducted — {self.full_name} | "
            f"{self.leave_type_name} | "
            f"Deducted: {self.total_days} | "
            f"Remaining: {new_remaining}"
        )

        frappe.msgprint(
            f"""
                <table style="width:100%; border-collapse:collapse; font-family:Arial;">
                    <tr style="background:#f0fff4;">
                        <td style="padding:10px; border:1px solid #ddd;"><b>Employee</b></td>
                        <td style="padding:10px; border:1px solid #ddd;">{self.full_name}</td>
                    </tr>
                    <tr>
                        <td style="padding:10px; border:1px solid #ddd;"><b>Leave Type</b></td>
                        <td style="padding:10px; border:1px solid #ddd;">{self.leave_type_name}</td>
                    </tr>
                    <tr style="background:#f0fff4;">
                        <td style="padding:10px; border:1px solid #ddd;"><b>Days Deducted</b></td>
                        <td style="padding:10px; border:1px solid #ddd; color:#e67e00;">
                            <b>{self.total_days} days</b>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding:10px; border:1px solid #ddd;"><b>Previous Balance</b></td>
                        <td style="padding:10px; border:1px solid #ddd;">{old_remaining} days</td>
                    </tr>
                    <tr style="background:#f0fff4;">
                        <td style="padding:10px; border:1px solid #ddd;"><b>Remaining Balance</b></td>
                        <td style="padding:10px; border:1px solid #ddd; color:green;">
                            <b>{new_remaining} days</b>
                        </td>
                    </tr>
                </table>
            """,
            title="✅ Leave Balance Deducted",
            indicator="green"
        )

    # ─────────────────────────────────────────
    # Restore Leave Balance
    # ─────────────────────────────────────────
    def _restore_leave_balance(self):
        if not self.employee_id or not self.leave_type_name:
            return

        # Loss of Pay — nothing to restore
        if self.leave_type_name == "Loss of Pay":
            return

        balance = self._get_balance()

        if not balance:
            return

        old_used      = balance.used_leave or 0
        old_remaining = balance.remaining_leaves or 0
        new_used      = max(old_used - (self.total_days or 0), 0)
        new_remaining = old_remaining + (self.total_days or 0)

        frappe.db.set_value(
            "Leave Balance",
            balance.name,
            {
                "used_leave":       new_used,
                "remaining_leaves": new_remaining
            }
        )
        frappe.db.commit()

        frappe.logger().info(
            f"✅ Balance Restored — {self.full_name} | "
            f"{self.leave_type_name} | "
            f"Restored: {self.total_days} | "
            f"Remaining: {new_remaining}"
        )

        frappe.msgprint(
            f"""
                <table style="width:100%; border-collapse:collapse; font-family:Arial;">
                    <tr style="background:#fff8f0;">
                        <td style="padding:10px; border:1px solid #ddd;"><b>Employee</b></td>
                        <td style="padding:10px; border:1px solid #ddd;">{self.full_name}</td>
                    </tr>
                    <tr>
                        <td style="padding:10px; border:1px solid #ddd;"><b>Leave Type</b></td>
                        <td style="padding:10px; border:1px solid #ddd;">{self.leave_type_name}</td>
                    </tr>
                    <tr style="background:#fff8f0;">
                        <td style="padding:10px; border:1px solid #ddd;"><b>Days Restored</b></td>
                        <td style="padding:10px; border:1px solid #ddd; color:#1a73e8;">
                            <b>{self.total_days} days</b>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding:10px; border:1px solid #ddd;"><b>Previous Balance</b></td>
                        <td style="padding:10px; border:1px solid #ddd;">{old_remaining} days</td>
                    </tr>
                    <tr style="background:#fff8f0;">
                        <td style="padding:10px; border:1px solid #ddd;"><b>New Balance</b></td>
                        <td style="padding:10px; border:1px solid #ddd; color:green;">
                            <b>{new_remaining} days</b>
                        </td>
                    </tr>
                </table>
            """,
            title="✅ Leave Balance Restored",
            indicator="blue"
        )

    # ─────────────────────────────────────────
    # Helper — Get Balance Record
    # ─────────────────────────────────────────
    def _get_balance(self):
        return frappe.db.get_value(
            "Leave Balance",
            {
                "employee_id":     self.employee_id,
                "leave_type_name": self.leave_type_name
            },
            ["name", "remaining_leaves", "used_leave"],
            as_dict=True
        )