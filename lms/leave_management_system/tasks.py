import frappe
from frappe.utils import nowdate, getdate, add_months, get_first_day, get_last_day


# ═════════════════════════════════════════
# DAILY JOB — Send Pending Approval Reminders
# ═════════════════════════════════════════
def send_pending_reminders():
    """
    Runs every day.
    Finds all Pending leave applications and
    sends a reminder email to the respective manager.
    """
    frappe.logger().info("⏰ Daily Job started — send_pending_reminders")

    pending_applications = frappe.db.sql("""
        SELECT
            application_id,
            full_name,
            employee_id,
            employee_email,
            manager_email,
            leave_type_name,
            from_date,
            to_date,
            total_days,
            application_date,
            reason
        FROM
            `tabLeave Application Details`
        WHERE
            status = 'Pending'
            AND manager_email IS NOT NULL
            AND manager_email != ''
        ORDER BY
            application_date ASC
    """, as_dict=True)

    if not pending_applications:
        frappe.logger().info("✅ No pending applications found — skipping reminders")
        return

    # Group by manager email
    manager_map = {}
    for app in pending_applications:
        email = app.manager_email
        if email not in manager_map:
            manager_map[email] = []
        manager_map[email].append(app)

    # Send one grouped email per manager
    for manager_email, applications in manager_map.items():
        _send_manager_reminder(manager_email, applications)

    frappe.logger().info(
        f"✅ Reminders sent to {len(manager_map)} manager(s) "
        f"for {len(pending_applications)} pending application(s)"
    )


def _send_manager_reminder(manager_email, applications):
    """Build and send grouped reminder email to one manager."""

    count = len(applications)
    subject = (
        f"⏳ Reminder: {count} Leave Application(s) Pending Your Approval"
    )

    # Build table rows
    rows_html = ""
    for i, app in enumerate(applications):
        bg = "#f8f9ff" if i % 2 == 0 else "#ffffff"
        rows_html += f"""
        <tr style="background:{bg};">
            <td style="padding:10px 12px;border:1px solid #e5e7eb;">
                <strong>{app.application_id}</strong>
            </td>
            <td style="padding:10px 12px;border:1px solid #e5e7eb;">
                {app.full_name}
            </td>
            <td style="padding:10px 12px;border:1px solid #e5e7eb;">
                {app.leave_type_name}
            </td>
            <td style="padding:10px 12px;border:1px solid #e5e7eb;">
                {app.from_date}
            </td>
            <td style="padding:10px 12px;border:1px solid #e5e7eb;">
                {app.to_date}
            </td>
            <td style="padding:10px 12px;border:1px solid #e5e7eb;
                       text-align:center;font-weight:700;color:#0f3460;">
                {app.total_days}
            </td>
            <td style="padding:10px 12px;border:1px solid #e5e7eb;color:#6b7280;">
                {app.application_date}
            </td>
        </tr>
        """

    message = f"""
    <div style="font-family:Arial,sans-serif;max-width:700px;margin:0 auto;">

        <div style="background:linear-gradient(135deg,#1a1a2e,#0f3460);
                    color:#fff;padding:20px 24px;border-radius:10px 10px 0 0;">
            <h2 style="margin:0;font-size:18px;">
                ⏳ Pending Leave Approvals — Daily Reminder
            </h2>
            <p style="margin:6px 0 0;opacity:0.7;font-size:12px;">
                Leave Management System — {nowdate()}
            </p>
        </div>

        <div style="border:1px solid #e5e7eb;border-top:none;
                    border-radius:0 0 10px 10px;padding:24px;">

            <div style="background:#fff3cd;border:1px solid #ffc107;
                        border-radius:8px;padding:12px 16px;margin-bottom:20px;">
                <strong style="color:#856404;">
                    ⚠️ {count} leave application(s) are awaiting your approval.
                </strong>
                <p style="color:#856404;margin:4px 0 0;font-size:12px;">
                    Please review and take action at the earliest.
                </p>
            </div>

            <table style="width:100%;border-collapse:collapse;font-size:13px;">
                <thead>
                    <tr style="background:#0f3460;color:#fff;">
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">App ID</th>
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">Employee</th>
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">Leave Type</th>
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">From</th>
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">To</th>
                        <th style="padding:10px 12px;text-align:center;
                                   border:1px solid #1e40af;">Days</th>
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">Applied On</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>

            <div style="margin-top:20px;padding:12px 16px;
                        background:#f0f4ff;border-radius:8px;
                        border-left:4px solid #4361ee;">
                <p style="margin:0;color:#1e40af;font-size:12px;">
                    💡 Log in to the Leave Management System to approve or
                    reject these applications.
                </p>
            </div>

            <p style="color:#9ca3af;font-size:11px;margin-top:20px;
                      border-top:1px solid #e5e7eb;padding-top:12px;">
                This is an automated daily reminder from Leave Management System.
                You are receiving this because you are listed as a manager
                for the above employees.
            </p>
        </div>
    </div>
    """

    try:
        frappe.sendmail(
            recipients=[manager_email],
            subject=subject,
            message=message,
            now=True
        )
        frappe.logger().info(
            f"✅ Reminder sent to {manager_email} "
            f"for {count} application(s)"
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to send reminder to {manager_email}: {str(e)}",
            "Leave Reminder Error"
        )


# ═════════════════════════════════════════
# MONTHLY JOB — Update Leave Balances
# ═════════════════════════════════════════
def update_monthly_balances():
    """
    Runs on the 1st of every month.
    - Resets Casual Leave balance for all active employees
    - Accrues Earned Leave (1.25 days per month for Full Time)
    - Logs a summary and notifies HR
    """
    frappe.logger().info("⏰ Monthly Job started — update_monthly_balances")

    today         = getdate(nowdate())
    current_year  = today.year
    current_month = today.month

    # Define monthly accrual rules per leave type and employee type
    accrual_rules = {
        "Casual Leave": {
            "Full Time": 1,
            "Part Time": 0.5,
            "Contract":  0.5,
            "Intern":    0.5
        },
        "Earned Leave": {
            "Full Time": 1.25
        },
        "Sick Leave": {
            "Full Time": 0.58,
            "Part Time": 0.25,
            "Contract":  0.25
        }
    }

    updated_count = 0
    skipped_count = 0
    log_rows      = []

    # Get all Leave Balance records for current year
    all_balances = frappe.db.sql("""
        SELECT
            name,
            employee_id,
            full_name,
            employee_type,
            leave_type_name,
            total_leaves,
            used_leave,
            remaining_leaves,
            year
        FROM
            `tabLeave Balance`
        WHERE
            year = %(year)s
    """, {"year": current_year}, as_dict=True)

    for balance in all_balances:
        leave_type    = balance.leave_type_name
        employee_type = balance.employee_type or "Full Time"

        # Check if this leave type has accrual rules
        if leave_type not in accrual_rules:
            skipped_count += 1
            continue

        type_rules = accrual_rules[leave_type]

        # Check if this employee type gets accrual
        if employee_type not in type_rules:
            skipped_count += 1
            continue

        accrual_days = type_rules[employee_type]

        old_total     = balance.total_leaves     or 0
        old_remaining = balance.remaining_leaves or 0
        new_total     = old_total     + accrual_days
        new_remaining = old_remaining + accrual_days

        # Update the balance record
        frappe.db.set_value(
            "Leave Balance",
            balance.name,
            {
                "total_leaves":     new_total,
                "remaining_leaves": new_remaining
            }
        )

        updated_count += 1
        log_rows.append({
            "employee":    balance.full_name,
            "leave_type":  leave_type,
            "accrued":     accrual_days,
            "new_total":   new_total,
            "new_remaining": new_remaining
        })

    frappe.db.commit()

    frappe.logger().info(
        f"✅ Monthly balance update complete — "
        f"Updated: {updated_count} | Skipped: {skipped_count}"
    )

    # Send summary report to HR (System Manager users)
    _send_monthly_summary_to_hr(
        updated_count,
        skipped_count,
        log_rows,
        current_month,
        current_year
    )


def _send_monthly_summary_to_hr(
    updated_count, skipped_count, log_rows,
    current_month, current_year
):
    """Send monthly balance update summary to all System Manager users."""

    hr_users = frappe.db.sql("""
        SELECT DISTINCT u.email
        FROM `tabUser` u
        JOIN `tabHas Role` hr ON hr.parent = u.name
        WHERE hr.role = 'System Manager'
        AND u.enabled = 1
        AND u.email NOT IN ('Administrator', 'Guest')
    """, as_dict=True)

    if not hr_users:
        frappe.logger().warning("No HR users found — skipping monthly summary email")
        return

    hr_emails = [u.email for u in hr_users if u.email]
    if not hr_emails:
        return

    month_name = [
        "", "January", "February", "March", "April",
        "May", "June", "July", "August", "September",
        "October", "November", "December"
    ][current_month]

    # Build summary table rows
    rows_html = ""
    for i, row in enumerate(log_rows[:50]):  # cap at 50 rows in email
        bg = "#f8f9ff" if i % 2 == 0 else "#ffffff"
        rows_html += f"""
        <tr style="background:{bg};">
            <td style="padding:8px 12px;border:1px solid #e5e7eb;">
                {row['employee']}
            </td>
            <td style="padding:8px 12px;border:1px solid #e5e7eb;">
                {row['leave_type']}
            </td>
            <td style="padding:8px 12px;border:1px solid #e5e7eb;
                       text-align:center;color:#28c76f;font-weight:700;">
                +{row['accrued']}
            </td>
            <td style="padding:8px 12px;border:1px solid #e5e7eb;
                       text-align:center;">
                {row['new_total']}
            </td>
            <td style="padding:8px 12px;border:1px solid #e5e7eb;
                       text-align:center;font-weight:700;color:#0f3460;">
                {row['new_remaining']}
            </td>
        </tr>
        """

    more_note = ""
    if len(log_rows) > 50:
        more_note = f"""
        <p style="color:#6b7280;font-size:12px;margin-top:8px;">
            ... and {len(log_rows) - 50} more records updated.
        </p>
        """

    subject = (
        f"📊 Monthly Leave Balance Update — {month_name} {current_year}"
    )

    message = f"""
    <div style="font-family:Arial,sans-serif;max-width:750px;margin:0 auto;">

        <div style="background:linear-gradient(135deg,#0f3460,#4361ee);
                    color:#fff;padding:20px 24px;border-radius:10px 10px 0 0;">
            <h2 style="margin:0;font-size:18px;">
                📊 Monthly Leave Balance Update Complete
            </h2>
            <p style="margin:6px 0 0;opacity:0.7;font-size:12px;">
                {month_name} {current_year} — Leave Management System
            </p>
        </div>

        <div style="border:1px solid #e5e7eb;border-top:none;
                    border-radius:0 0 10px 10px;padding:24px;">

            <!-- Summary Cards -->
            <div style="display:flex;gap:12px;margin-bottom:24px;">
                <div style="flex:1;background:#d1fae5;border-radius:8px;
                            padding:16px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:#065f46;">
                        {updated_count}
                    </div>
                    <div style="font-size:11px;color:#065f46;
                                text-transform:uppercase;letter-spacing:1px;">
                        Records Updated
                    </div>
                </div>
                <div style="flex:1;background:#f3f4f6;border-radius:8px;
                            padding:16px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:#374151;">
                        {skipped_count}
                    </div>
                    <div style="font-size:11px;color:#374151;
                                text-transform:uppercase;letter-spacing:1px;">
                        Records Skipped
                    </div>
                </div>
                <div style="flex:1;background:#e0e7ff;border-radius:8px;
                            padding:16px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:#1e40af;">
                        {current_month}/{current_year}
                    </div>
                    <div style="font-size:11px;color:#1e40af;
                                text-transform:uppercase;letter-spacing:1px;">
                        Period
                    </div>
                </div>
            </div>

            <!-- Detail Table -->
            <h3 style="font-size:13px;font-weight:700;
                       text-transform:uppercase;letter-spacing:1px;
                       color:#0f3460;border-bottom:2px solid #e0e7ff;
                       padding-bottom:8px;margin-bottom:14px;">
                Update Details
            </h3>

            <table style="width:100%;border-collapse:collapse;font-size:13px;">
                <thead>
                    <tr style="background:#0f3460;color:#fff;">
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">Employee</th>
                        <th style="padding:10px 12px;text-align:left;
                                   border:1px solid #1e40af;">Leave Type</th>
                        <th style="padding:10px 12px;text-align:center;
                                   border:1px solid #1e40af;">Accrued</th>
                        <th style="padding:10px 12px;text-align:center;
                                   border:1px solid #1e40af;">New Total</th>
                        <th style="padding:10px 12px;text-align:center;
                                   border:1px solid #1e40af;">Remaining</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
            {more_note}

            <p style="color:#9ca3af;font-size:11px;margin-top:20px;
                      border-top:1px solid #e5e7eb;padding-top:12px;">
                This is an automated monthly summary from Leave Management System.
                Accrual rules: Casual Leave (FT:1, PT/Contract:0.5, Intern:0.5) |
                Earned Leave (FT:1.25) | Sick Leave (FT:0.58, PT/Contract:0.25)
            </p>
        </div>
    </div>
    """

    try:
        frappe.sendmail(
            recipients=hr_emails,
            subject=subject,
            message=message,
            now=True
        )
        frappe.logger().info(
            f"✅ Monthly summary sent to {hr_emails}"
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to send monthly summary: {str(e)}",
            "Leave Monthly Summary Error"
        )