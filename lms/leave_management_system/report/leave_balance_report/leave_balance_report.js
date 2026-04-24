// Copyright (c) 2026, sivakumar Avula and contributors
// For license information, please see license.txt

frappe.query_reports["Leave Balance Report"] = {
	"filters": [

	]
};
frappe.query_reports['Leave Balance Report'] = {
    filters: [
        {
            fieldname: 'department',
            label: 'Department',
            fieldtype: 'Link',
            options: 'Department'
        },
        {
            fieldname: 'employee_id',
            label: 'Employee',
            fieldtype: 'Link',
            options: 'Employee Details'
        },
        {
            fieldname: 'leave_type_name',
            label: 'Leave Type',
            fieldtype: 'Link',
            options: 'Leave Type Details'
        },
        {
            fieldname: 'employee_type',
            label: 'Employee Type',
            fieldtype: 'Select',
            options: '\nIntern\nContract\nPart Time\nFull Time'
        },
        {
            fieldname: 'year',
            label: 'Year',
            fieldtype: 'Int',
            default: new Date().getFullYear()
        }
    ],

    formatter: function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);

        // Color remaining leaves based on status
        if (column.fieldname === 'remaining_leaves' && data) {
            let remaining = data.remaining_leaves || 0;
            let total     = data.total_leaves || 1;
            let pct       = (remaining / total) * 100;

            if (remaining === 0) {
                value = `<span style="color:red;font-weight:bold;">${remaining}</span>`;
            } else if (pct <= 25) {
                value = `<span style="color:#e67e00;font-weight:bold;">${remaining}</span>`;
            } else if (pct <= 50) {
                value = `<span style="color:#f1c40f;font-weight:bold;">${remaining}</span>`;
            } else {
                value = `<span style="color:green;font-weight:bold;">${remaining}</span>`;
            }
        }

        // Color used leaves
        if (column.fieldname === 'used_leave' && data) {
            let used  = data.used_leave  || 0;
            let total = data.total_leaves || 1;
            let pct   = (used / total) * 100;

            if (pct >= 100) {
                value = `<span style="color:red;font-weight:bold;">${used}</span>`;
            } else if (pct >= 75) {
                value = `<span style="color:#e67e00;font-weight:bold;">${used}</span>`;
            } else {
                value = `<span style="color:#333;">${used}</span>`;
            }
        }

        return value;
    },

    onload: function(report) {
        // Add Export to Excel button
        report.page.add_inner_button('Export to Excel', function() {
            report.export_report('Excel');
        });
    }
};