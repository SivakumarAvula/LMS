import frappe
from frappe.utils import nowdate, get_fullname


# ─────────────────────────────────────────
# After Insert — New Application Submitted
# ─────────────────────────────────────────
def after_insert(doc, method=None):
    """
    Fires when a new Leave Application is created.
    Sends notification to the manager.
    """
    frappe.logger().info(
        f"after_insert — New application {doc.application_id} "
        f"by {doc.full_name}"
    )
    _notify_manager_new_application(doc)


# ─────────────────────────────────────────
# On Update — Status Changed
# ─────────────────────────────────────────
def on_update(doc, method=None):
    """
    Fires on every save.
    Sends notification to employee when status changes.
    """
    old_status = frappe.db.get_value(
        "Leave Application Details",
        doc.name,
        "status"
    )

    frappe.logger().info(
        f"on_update event — {doc.application_id} | "
        f"Old: {old_status} | New: {doc.status}"
    )

    if doc.status == "Approved" and old_status != "Approved":
        _notify_employee_approved(doc)

    elif doc.status == "Rejected" and old_status != "Rejected":
        _notify_employee_rejected(doc)


# ─────────────────────────────────────────
# On Cancel — Application Cancelled
# ─────────────────────────────────────────
def on_cancel(doc, method=None):
    """
    Fires when a Leave Application is cancelled.
    Notifies manager about cancellation.
    """
    frappe.logger().info(
        f"on_cancel — {doc.application_id} cancelled by {doc.full_name}"
    )
    _notify_manager_cancelled(doc)


# ═════════════════════════════════════════
# Email Notification Helpers
# ═════════════════════════════════════════

def _notify_manager_new_application(doc):
    """Send email to manager when new leave is applied."""
    if not doc.manager_email:
        frappe.logger().warning(
            f"No manager email for {doc.application_id} — skipping notification"
        )
        return

    subject = f"📋 New Leave Application — {doc.full_name} [{doc.application_id}]"

    message = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">

        <div style="background:#1a1a2e;color:#fff;padding:20px 24px;border-radius:10px 10px 0 0;">
            <h2 style="margin:0;font-size:18px;">New Leave Application Received</h2>
            <p style="margin:4px 0 0;opacity:0.7;font-size:12px;">Leave Management System</p>
        </div>

        <div style="border:1px solid #e5e7eb;border-top:none;
                    border-radius:0 0 10px 10px;padding:24px;">

            <p style="color:#374151;margin-bottom:20px;">
                A new leave application has been submitted and requires your review.
            </p>

            <table style="width:100%;border-collapse:collapse;margin-bottom:20px;">
                <tr style="background:#f8f9ff;">
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;
                               font-size:12px;text-transform:uppercase;
                               width:40%;">Application ID</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:700;color:#1a1a2e;">
                        {doc.application_id}
                    </td>
                </tr>
                <tr>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">Employee</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               color:#1a1a2e;">{doc.full_name}</td>
                </tr>
                <tr style="background:#f8f9ff;">
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">Department</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               color:#1a1a2e;">{doc.department or '—'}</td>
                </tr>
                <tr>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">Leave Type</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               color:#1a1a2e;">{doc.leave_type_name}</td>
                </tr>
                <tr style="background:#f8f9ff;">
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">From Date</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               color:#1a1a2e;">{doc.from_date}</td>
                </tr>
                <tr>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">To Date</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               color:#1a1a2e;">{doc.to_date}</td>
                </tr>
                <tr style="background:#f8f9ff;">
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">Total Days</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:700;color:#0f3460;">
                        {doc.total_days} day(s)
                    </td>
                </tr>
                <tr>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               font-weight:600;color:#6b7280;font-size:12px;
                               text-transform:uppercase;">Reason</td>
                    <td style="padding:10px 14px;border:1px solid #e5e7eb;
                               color:#1a1a2e;">{doc.reason or '—'}</td>
                </tr>
            </table>

            <div style="background:#fff3cd;border:1px solid #ffc107;
                        border-radius:8px;padding:12px 16px;margin-bottom:20px;">
                <strong style="color:#856404;">⏳ Action Required:</strong>
                <span style="color:#856404;">
                    Please review and approve or reject this application.
                </span>
            </div>

            <p style="color:#9ca3af;font-size:11px;margin-top:20px;
                      border-top:1px solid #e5e7eb;padding-top:12px;">
                This is an automated notification from Leave Management System.
            </p>
        </div>
    </div>
    """

    try:
        frappe.sendmail(
            recipients=[doc.manager_email],
            subject=subject,
            message=message,
            now=True
        )
        frappe.logger().info(
            f"✅ Manager notified — {doc.manager_email} for {doc.application_id}"
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to notify manager for {doc.application_id}: {str(e)}",
            "Leave Notification Error"
        )


def _notify_employee_approved(doc):
    """Send approval email to employee."""
    if not doc.employee_email:
        return

    subject = f"✅ Leave Approved — {doc.application_id}"

    message = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">

        <div style="background:linear-gradient(135deg,#065f46,#28c76f);
                    color:#fff;padding:20px 24px;border-radius:10px 10px 0 0;">
            <h2 style="margin:0;font-size:18px;">✅ Leave Application Approved</h2>
            <p style="margin:4px 0 0;opacity:0.8;font-size:12px;">
                Leave Management System
            </p>
        </div>

        <div style="border:1px solid #d1fae5;border-top:none;
                    border-radius:0 0 10px 10px;padding:24px;">

            <p style="color:#065f46;font-size:15px;font-weight:600;
                      margin-bottom:16px;">
                Dear {doc.full_name},
            </p>
            <p style="color:#374151;margin-bottom:20px;">
                Your leave application has been
                <strong style="color:#28c76f;">approved</strong>.
                Here are the details:
            </p>

            <div style="background:#d1fae5;border-radius:8px;
                        padding:16px 20px;margin-bottom:20px;">
                <table style="width:100%;">
                    <tr>
                        <td style="color:#065f46;font-weight:600;
                                   padding:4px 0;width:50%;">
                            Application ID
                        </td>
                        <td style="color:#065f46;font-weight:700;">
                            {doc.application_id}
                        </td>
                    </tr>
                    <tr>
                        <td style="color:#065f46;font-weight:600;padding:4px 0;">
                            Leave Type
                        </td>
                        <td style="color:#065f46;">{doc.leave_type_name}</td>
                    </tr>
                    <tr>
                        <td style="color:#065f46;font-weight:600;padding:4px 0;">
                            Duration
                        </td>
                        <td style="color:#065f46;">
                            {doc.from_date} to {doc.to_date}
                        </td>
                    </tr>
                    <tr>
                        <td style="color:#065f46;font-weight:600;padding:4px 0;">
                            Total Days
                        </td>
                        <td style="color:#065f46;font-weight:700;">
                            {doc.total_days} day(s)
                        </td>
                    </tr>
                    <tr>
                        <td style="color:#065f46;font-weight:600;padding:4px 0;">
                            Approved By
                        </td>
                        <td style="color:#065f46;">
                            {doc.reviewed_by or 'HR Manager'}
                        </td>
                    </tr>
                </table>
            </div>

            <p style="color:#374151;">
                Your leave balance has been updated accordingly.
                Please ensure proper handover before your leave begins.
            </p>

            <p style="color:#9ca3af;font-size:11px;margin-top:20px;
                      border-top:1px solid #e5e7eb;padding-top:12px;">
                This is an automated notification from Leave Management System.
            </p>
        </div>
    </div>
    """

    try:
        frappe.sendmail(
            recipients=[doc.employee_email],
            subject=subject,
            message=message,
            now=True
        )
        frappe.logger().info(
            f"✅ Employee notified of approval — {doc.employee_email}"
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to notify employee approval {doc.application_id}: {str(e)}",
            "Leave Notification Error"
        )


def _notify_employee_rejected(doc):
    """Send rejection email to employee."""
    if not doc.employee_email:
        return

    subject = f"❌ Leave Rejected — {doc.application_id}"

    message = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">

        <div style="background:linear-gradient(135deg,#991b1b,#ef4444);
                    color:#fff;padding:20px 24px;border-radius:10px 10px 0 0;">
            <h2 style="margin:0;font-size:18px;">❌ Leave Application Rejected</h2>
            <p style="margin:4px 0 0;opacity:0.8;font-size:12px;">
                Leave Management System
            </p>
        </div>

        <div style="border:1px solid #fee2e2;border-top:none;
                    border-radius:0 0 10px 10px;padding:24px;">

            <p style="color:#991b1b;font-size:15px;font-weight:600;
                      margin-bottom:16px;">
                Dear {doc.full_name},
            </p>
            <p style="color:#374151;margin-bottom:20px;">
                We regret to inform you that your leave application has been
                <strong style="color:#ef4444;">rejected</strong>.
            </p>

            <div style="background:#fee2e2;border-radius:8px;
                        padding:16px 20px;margin-bottom:20px;">
                <table style="width:100%;">
                    <tr>
                        <td style="color:#991b1b;font-weight:600;
                                   padding:4px 0;width:50%;">
                            Application ID
                        </td>
                        <td style="color:#991b1b;font-weight:700;">
                            {doc.application_id}
                        </td>
                    </tr>
                    <tr>
                        <td style="color:#991b1b;font-weight:600;padding:4px 0;">
                            Leave Type
                        </td>
                        <td style="color:#991b1b;">{doc.leave_type_name}</td>
                    </tr>
                    <tr>
                        <td style="color:#991b1b;font-weight:600;padding:4px 0;">
                            Duration
                        </td>
                        <td style="color:#991b1b;">
                            {doc.from_date} to {doc.to_date}
                        </td>
                    </tr>
                    <tr>
                        <td style="color:#991b1b;font-weight:600;padding:4px 0;">
                            Reviewed By
                        </td>
                        <td style="color:#991b1b;">
                            {doc.reviewed_by or 'HR Manager'}
                        </td>
                    </tr>
                    {"<tr><td style='color:#991b1b;font-weight:600;padding:4px 0;'>Rejection Reason</td><td style='color:#991b1b;'>" + doc.rejection_reason + "</td></tr>" if doc.rejection_reason else ""}
                </table>
            </div>

            <p style="color:#374151;">
                Please contact your manager or HR department for more information.
                You may submit a revised application if needed.
            </p>

            <p style="color:#9ca3af;font-size:11px;margin-top:20px;
                      border-top:1px solid #e5e7eb;padding-top:12px;">
                This is an automated notification from Leave Management System.
            </p>
        </div>
    </div>
    """

    try:
        frappe.sendmail(
            recipients=[doc.employee_email],
            subject=subject,
            message=message,
            now=True
        )
        frappe.logger().info(
            f"✅ Employee notified of rejection — {doc.employee_email}"
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to notify employee rejection {doc.application_id}: {str(e)}",
            "Leave Notification Error"
        )


def _notify_manager_cancelled(doc):
    """Notify manager when employee cancels an approved leave."""
    if not doc.manager_email:
        return

    subject = f"🚫 Leave Cancelled — {doc.full_name} [{doc.application_id}]"

    message = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">

        <div style="background:#4b5563;color:#fff;padding:20px 24px;
                    border-radius:10px 10px 0 0;">
            <h2 style="margin:0;font-size:18px;">🚫 Leave Application Cancelled</h2>
            <p style="margin:4px 0 0;opacity:0.8;font-size:12px;">
                Leave Management System
            </p>
        </div>

        <div style="border:1px solid #e5e7eb;border-top:none;
                    border-radius:0 0 10px 10px;padding:24px;">

            <p style="color:#374151;margin-bottom:16px;">
                The following leave application has been cancelled.
                The leave balance has been restored automatically.
            </p>

            <div style="background:#f3f4f6;border-radius:8px;
                        padding:16px 20px;margin-bottom:20px;">
                <table style="width:100%;">
                    <tr>
                        <td style="color:#374151;font-weight:600;
                                   padding:4px 0;width:50%;">
                            Application ID
                        </td>
                        <td style="color:#374151;font-weight:700;">
                            {doc.application_id}
                        </td>
                    </tr>
                    <tr>
                        <td style="color:#374151;font-weight:600;padding:4px 0;">
                            Employee
                        </td>
                        <td style="color:#374151;">{doc.full_name}</td>
                    </tr>
                    <tr>
                        <td style="color:#374151;font-weight:600;padding:4px 0;">
                            Leave Type
                        </td>
                        <td style="color:#374151;">{doc.leave_type_name}</td>
                    </tr>
                    <tr>
                        <td style="color:#374151;font-weight:600;padding:4px 0;">
                            Duration
                        </td>
                        <td style="color:#374151;">
                            {doc.from_date} to {doc.to_date}
                            ({doc.total_days} day(s))
                        </td>
                    </tr>
                </table>
            </div>

            <p style="color:#9ca3af;font-size:11px;margin-top:20px;
                      border-top:1px solid #e5e7eb;padding-top:12px;">
                This is an automated notification from Leave Management System.
            </p>
        </div>
    </div>
    """

    try:
        frappe.sendmail(
            recipients=[doc.manager_email],
            subject=subject,
            message=message,
            now=True
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to notify manager cancellation {doc.application_id}: {str(e)}",
            "Leave Notification Error"
        )