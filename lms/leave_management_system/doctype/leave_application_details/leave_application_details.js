// ─────────────────────────────────────────
// Public Holidays
// ─────────────────────────────────────────
const PUBLIC_HOLIDAYS = [
    '2026-01-01', // New Year
    '2026-01-14', // Pongal
    '2026-01-26', // Republic Day
    '2026-03-30', // Holi
    '2026-04-14', // Ambedkar Jayanti
    '2026-08-15', // Independence Day
    '2026-10-02', // Gandhi Jayanti
    '2026-10-24', // Dussehra
    '2026-11-14', // Diwali
    '2026-12-25', // Christmas
];

const LEAVE_LIMITS = {
    'Casual Leave':    { max_days: 3,   label: '3 days' },
    'Sick Leave':      { max_days: 7,   label: '7 days' },
    'Earned Leave':    { max_days: 15,  label: '15 days' },
    'Maternity Leave': { max_days: 180, label: '6 months (180 days)' },
    'Paternity Leave': { max_days: 15,  label: '15 days' },
    'Loss of Pay':     { max_days: 5,   label: '5 days' }
};

// ✅ Global flag — prevents any duplicate popup from firing
let _popup_shown = false;

function show_popup(opts) {
    // If a popup was just shown, block duplicates for 300ms
    if (_popup_shown) return;
    _popup_shown = true;
    frappe.msgprint(opts);
    setTimeout(function() { _popup_shown = false; }, 300);
}

// ─────────────────────────────────────────
frappe.ui.form.on('Leave Application Details', {

    onload: function(frm) {
        if (!frm.doc.application_date) {
            frm.set_value('application_date', frappe.datetime.get_today());
        }
        if (frm.is_new()) {
            frm.set_value('status', 'Pending');
        }
        frm.set_df_property('documents', 'hidden', 1);
        frm.set_df_property('documents', 'reqd', 0);

        // Auto generate Application ID
        if (frm.is_new() && !frm.doc.application_id) {
            frappe.call({
                method: 'frappe.client.get_count',
                args: { doctype: 'Leave Application Details' },
                callback: function(r) {
                    let count = (r.message || 0) + 1;
                    let year = new Date().getFullYear();
                    let id = 'LA-' + year + '-' + String(count).padStart(3, '0');
                    frm.set_value('application_id', id);
                }
            });
        }
    },

    employee_id: function(frm) {
        if (frm.doc.employee_id) {
            frappe.db.get_doc('Employee Details', frm.doc.employee_id)
            .then(function(emp) {
                frm.set_value('full_name', emp.full_name);
                frm.set_value('department', emp.department);
                frm.set_value('designation', emp.designation);
                frm.set_value('employee_email', emp.company_email);
                frm.employee_type = emp.employee_type;
                update_leave_type_filter(frm, emp.employee_type);

                show_popup({
                    title: '👤 Employee Info',
                    message: `Employee Type: <b>${emp.employee_type}</b>`,
                    indicator: 'blue'
                });
            });
        }
    },

    leave_type_name: function(frm) {
        if (frm.doc.leave_type_name) {
            show_leave_type_info(frm);
            // ✅ Delay check_balance so it doesn't stack with info popup
            setTimeout(function() {
                check_balance(frm);
            }, 400);
            toggle_document_field(frm);
            if (frm.doc.from_date && frm.doc.to_date) {
                calculate_days(frm);
            }
        }
    },

    from_date: function(frm) {
        let today = frappe.datetime.get_today();
        if (frm.doc.from_date < today) {
            // ✅ Use show_popup — blocks any duplicate
            show_popup({
                title: 'Invalid Date',
                message: '❌ From Date cannot be a past date.',
                indicator: 'red'
            });
            // ✅ Delay set_value so popup shows before field clears
            setTimeout(function() {
                frm.set_value('from_date', '');
            }, 100);
            return;
        }
        let warning = get_date_warning(frm.doc.from_date);
        if (warning) {
            show_popup({
                title: '📅 Date Notice',
                message: warning,
                indicator: 'orange'
            });
        }
        calculate_days(frm);
    },

    to_date: function(frm) {
        let today = frappe.datetime.get_today();
        if (frm.doc.to_date < today) {
            // ✅ Use show_popup — blocks any duplicate
            show_popup({
                title: 'Invalid Date',
                message: '❌ To Date cannot be a past date.',
                indicator: 'red'
            });
            setTimeout(function() {
                frm.set_value('to_date', '');
            }, 100);
            return;
        }
        let warning = get_date_warning(frm.doc.to_date);
        if (warning) {
            show_popup({
                title: '📅 Date Notice',
                message: warning,
                indicator: 'orange'
            });
        }
        calculate_days(frm);
        toggle_document_field(frm);
    },

    leave_session: function(frm) {
        calculate_days(frm);
    },

    refresh: function(frm) {
        frm.set_df_property('status', 'read_only', 1);
        frm.set_df_property('reviewed_by', 'read_only', 1);
        toggle_document_field(frm);
    },

    validate: function(frm) {
        if (!frm.doc.employee_id) {
            frappe.throw('❌ Please select an Employee');
        }
        if (!frm.doc.leave_type_name) {
            frappe.throw('❌ Please select a Leave Type');
        }
        if (!frm.doc.from_date || !frm.doc.to_date) {
            frappe.throw('❌ Please select From Date and To Date');
        }
        if (frm.doc.to_date < frm.doc.from_date) {
            frappe.throw('❌ To Date cannot be before From Date');
        }
        if (!frm.doc.reason) {
            frappe.throw('❌ Please enter a Reason for leave');
        }
        if (frm.doc.leave_type_name === 'Sick Leave' && frm.doc.total_days > 6) {
            if (!frm.doc.documents) {
                frappe.throw('❌ Medical document required for Sick Leave more than 6 days');
            }
        }
        if (frm.doc.leave_type_name === 'Maternity Leave') {
            if (!frm.doc.documents) {
                frappe.throw('❌ Medical document required for Maternity Leave');
            }
        }
    }
});


// ─────────────────────────────────────────
// Weekend + Holiday Functions
// ─────────────────────────────────────────
function is_weekend(date_str) {
    let date = new Date(date_str);
    let day = date.getDay();
    return day === 0 || day === 6;
}

function is_holiday(date_str) {
    return PUBLIC_HOLIDAYS.includes(date_str);
}

function get_date_warning(date_str) {
    if (is_holiday(date_str)) {
        return `🟠 <b>${date_str}</b> is a Public Holiday — will be excluded from leave count.`;
    }
    if (is_weekend(date_str)) {
        let day_name = new Date(date_str).getDay() === 0 ? 'Sunday' : 'Saturday';
        return `🔵 <b>${date_str}</b> is a ${day_name} (Weekend) — will be excluded from leave count.`;
    }
    return null;
}

function count_working_days(from_str, to_str) {
    let from = new Date(from_str);
    let to = new Date(to_str);
    let working_days = 0;
    let weekends = [];
    let holidays = [];
    let current = new Date(from);

    while (current <= to) {
        let date_str = current.toISOString().split('T')[0];
        if (is_holiday(date_str)) {
            holidays.push(date_str);
        } else if (is_weekend(date_str)) {
            weekends.push(date_str);
        } else {
            working_days++;
        }
        current.setDate(current.getDate() + 1);
    }

    return { working_days, weekends, holidays };
}


// ─────────────────────────────────────────
// Calculate Days
// ─────────────────────────────────────────
function calculate_days(frm) {
    if (!frm.doc.from_date || !frm.doc.to_date) return;

    if (frm.doc.to_date < frm.doc.from_date) {
        show_popup({
            title: 'Invalid Date',
            message: '❌ To Date cannot be before From Date',
            indicator: 'red'
        });
        frm.set_value('to_date', '');
        return;
    }

    // Half day
    if (frm.doc.leave_session === 'First Half' ||
        frm.doc.leave_session === 'Second Half') {
        frm.set_value('total_days', 0.5);
        show_popup({
            title: '📅 Half Day Leave',
            message: 'Total Days set to <b>0.5</b> (Half Day)',
            indicator: 'green'
        });
        return;
    }

    // Count working days
    let result = count_working_days(frm.doc.from_date, frm.doc.to_date);
    let working_days = result.working_days;
    let weekends = result.weekends;
    let holidays = result.holidays;

    let total_calendar = frappe.datetime.get_diff(
        frappe.datetime.str_to_obj(frm.doc.to_date),
        frappe.datetime.str_to_obj(frm.doc.from_date)
    ) + 1;

    // Validate max days per leave type
    if (frm.doc.leave_type_name && LEAVE_LIMITS[frm.doc.leave_type_name]) {
        let limit = LEAVE_LIMITS[frm.doc.leave_type_name];
        if (working_days > limit.max_days) {
            show_popup({
                title: 'Exceeds Leave Limit',
                message: `❌ <b>${frm.doc.leave_type_name}</b> allows maximum <b>${limit.label}</b> at a time.<br>You selected <b>${working_days} working days</b>.`,
                indicator: 'red'
            });
            frm.set_value('to_date', '');
            frm.set_value('total_days', 0);
            return;
        }
    }

    frm.set_value('total_days', working_days);

    let weekend_text = weekends.length > 0
        ? `<tr style="background:#fff8f0;">
               <td style="padding:8px;border:1px solid #ddd;">
                   <b>🔵 Weekends Excluded</b>
               </td>
               <td style="padding:8px;border:1px solid #ddd;color:#1a73e8;">
                   ${weekends.length} day(s)<br>
                   <small>${weekends.join(', ')}</small>
               </td>
           </tr>`
        : '';

    let holiday_text = holidays.length > 0
        ? `<tr style="background:#fff8f0;">
               <td style="padding:8px;border:1px solid #ddd;">
                   <b>🟠 Holidays Excluded</b>
               </td>
               <td style="padding:8px;border:1px solid #ddd;color:#e67e00;">
                   ${holidays.length} day(s)<br>
                   <small>${holidays.join(', ')}</small>
               </td>
           </tr>`
        : '';

    // ✅ Always one single popup via show_popup
    show_popup({
        title: '📅 Leave Duration Summary',
        message: `
            <table style="width:100%;border-collapse:collapse;">
                <tr style="background:#f0f4ff;">
                    <td style="padding:8px;border:1px solid #ddd;">
                        <b>Total Calendar Days</b>
                    </td>
                    <td style="padding:8px;border:1px solid #ddd;">
                        ${total_calendar} days
                    </td>
                </tr>
                ${weekend_text}
                ${holiday_text}
                <tr style="background:#f0fff4;">
                    <td style="padding:8px;border:1px solid #ddd;">
                        <b>✅ Working Days Applied</b>
                    </td>
                    <td style="padding:8px;border:1px solid #ddd;
                               color:green;font-size:16px;">
                        <b>${working_days} days</b>
                    </td>
                </tr>
            </table>
        `,
        indicator: 'green'
    });

    toggle_document_field(frm);
}


// ─────────────────────────────────────────
// Documents Field Toggle
// ─────────────────────────────────────────
function toggle_document_field(frm) {
    let show = false;
    let message = '';

    if (frm.doc.leave_type_name === 'Maternity Leave') {
        show = true;
        message = '📎 Medical document is mandatory for Maternity Leave';
    } else if (frm.doc.leave_type_name === 'Sick Leave') {
        if ((frm.doc.total_days || 0) > 6) {
            show = true;
            message = '📎 Medical document required for Sick Leave more than 6 days';
        }
    }

    frm.set_df_property('documents', 'hidden', show ? 0 : 1);
    frm.set_df_property('documents', 'reqd', show ? 1 : 0);
    frm.refresh_field('documents');

    // ✅ Only show document popup if not already showing another popup
    if (show && message) {
        setTimeout(function() {
            show_popup({
                title: '📎 Document Required',
                message: message,
                indicator: 'orange'
            });
        }, 500);
    }
}


// ─────────────────────────────────────────
// Show Leave Type Info
// ─────────────────────────────────────────
function show_leave_type_info(frm) {
    if (frm.doc.leave_type_name && LEAVE_LIMITS[frm.doc.leave_type_name]) {
        let limit = LEAVE_LIMITS[frm.doc.leave_type_name];
        show_popup({
            title: 'ℹ️ Leave Type Info',
            message: `<b>${frm.doc.leave_type_name}</b>: Maximum <b>${limit.label}</b> per application`,
            indicator: 'blue'
        });
    }
}


// ─────────────────────────────────────────
// Leave Type Filter by Employee Type
// ─────────────────────────────────────────
function update_leave_type_filter(frm, employee_type) {
    const leave_rules = {
        'Intern':    ['Casual Leave'],
        'Contract':  ['Casual Leave', 'Sick Leave', 'Loss of Pay'],
        'Part Time': ['Casual Leave', 'Sick Leave', 'Loss of Pay'],
        'Full Time': [
            'Casual Leave', 'Sick Leave', 'Earned Leave',
            'Maternity Leave', 'Paternity Leave', 'Loss of Pay'
        ]
    };

    let allowed = leave_rules[employee_type] || ['Casual Leave'];

    frm.set_query('leave_type_name', function() {
        return {
            filters: [
                ['Leave Type Details', 'leave_type_name', 'in', allowed]
            ]
        };
    });
}


// ─────────────────────────────────────────
// Check Leave Balance
// ─────────────────────────────────────────
function check_balance(frm) {
    if (frm.doc.employee_id && frm.doc.leave_type_name) {
        frappe.call({
            method: 'frappe.client.get_list',
            args: {
                doctype: 'Leave Balance',
                filters: [
                    ['employee_id', '=', frm.doc.employee_id],
                    ['leave_type_name', '=', frm.doc.leave_type_name]
                ],
                fields: ['remaining_leaves', 'total_leaves', 'used_leave'],
                limit: 1
            },
            callback: function(r) {
                if (r.message && r.message.length > 0) {
                    let data = r.message[0];
                    let remaining = data.remaining_leaves || 0;
                    let indicator = remaining > 3 ? 'green' : 'orange';

                    show_popup({
                        title: '🗂️ Leave Balance',
                        message: `
                            <table style="width:100%;border-collapse:collapse;">
                                <tr style="background:#f0f4ff;">
                                    <td style="padding:8px;border:1px solid #ddd;">
                                        <b>Total Leaves</b>
                                    </td>
                                    <td style="padding:8px;border:1px solid #ddd;
                                               font-weight:700;">
                                        ${data.total_leaves}
                                    </td>
                                </tr>
                                <tr>
                                    <td style="padding:8px;border:1px solid #ddd;">
                                        <b>Used Leaves</b>
                                    </td>
                                    <td style="padding:8px;border:1px solid #ddd;
                                               color:#e67e00;font-weight:700;">
                                        ${data.used_leave}
                                    </td>
                                </tr>
                                <tr style="background:#f0fff4;">
                                    <td style="padding:8px;border:1px solid #ddd;">
                                        <b>Remaining Leaves</b>
                                    </td>
                                    <td style="padding:8px;border:1px solid #ddd;
                                               color:${remaining > 3 ? 'green' : '#e67e00'};
                                               font-size:16px;font-weight:700;">
                                        ${remaining}
                                    </td>
                                </tr>
                            </table>
                        `,
                        indicator: indicator
                    });
                } else {
                    show_popup({
                        title: '⚠️ No Balance Found',
                        message: `No leave balance record found for this employee for <b>${frm.doc.leave_type_name}</b>.<br>Please create a Leave Balance record first.`,
                        indicator: 'red'
                    });
                }
            }
        });
    }
}