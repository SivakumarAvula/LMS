// Copyright (c) 2026, sivakumar Avula and contributors
// For license information, please see license.txt

frappe.query_reports["Leave Application Report"] = {
	"filters": [

	]
};
frappe.query_reports['Leave Application Report'] = {
    filters: [
        {
            fieldname: 'employee_id',
            label: 'Employee',
            fieldtype: 'Link',
            options: 'Employee Details'
        },
        {
            fieldname: 'department',
            label: 'Department',
            fieldtype: 'Link',
            options: 'Department'
        },
        {
            fieldname: 'leave_type_name',
            label: 'Leave Type',
            fieldtype: 'Link',
            options: 'Leave Type Details'
        },
        {
            fieldname: 'status',
            label: 'Status',
            fieldtype: 'Select',
            options: '\nPending\nApproved\nRejected\nCancelled'
        },
        {
            fieldname: 'from_date',
            label: 'From Date',
            fieldtype: 'Date'
        },
        {
            fieldname: 'to_date',
            label: 'To Date',
            fieldtype: 'Date'
        }
    ],

    formatter: function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);

        // Color status column
        if (column.fieldname === 'status' && data) {
            const colors = {
                'Approved':  'green',
                'Rejected':  'red',
                'Pending':   '#e67e00',
                'Cancelled': '#95a5a6'
            };
            const icons = {
                'Approved':  '✅',
                'Rejected':  '❌',
                'Pending':   '⏳',
                'Cancelled': '🚫'
            };
            let color = colors[data.status] || '#333';
            let icon  = icons[data.status]  || '';
            value = `<span style="color:${color};font-weight:bold;">${icon} ${data.status}</span>`;
        }

        // Color total days
        if (column.fieldname === 'total_days' && data) {
            let days = data.total_days || 0;
            let color = days >= 5 ? '#e67e00' : 'inherit';
            value = `<span style="color:${color};font-weight:bold;">${days}</span>`;
        }

        return value;
    },

    onload: function(report) {
        // Add Export to Excel button
        report.page.add_inner_button('Export to Excel', function() {
            report.export_report('Excel');
        });

        // Add quick filter buttons
        report.page.add_inner_button('Show Pending', function() {
            frappe.query_report.set_filter_value('status', 'Pending');
            frappe.query_report.refresh();
        }, 'Quick Filters');

        report.page.add_inner_button('Show Approved', function() {
            frappe.query_report.set_filter_value('status', 'Approved');
            frappe.query_report.refresh();
        }, 'Quick Filters');

        report.page.add_inner_button('Show Rejected', function() {
            frappe.query_report.set_filter_value('status', 'Rejected');
            frappe.query_report.refresh();
        }, 'Quick Filters');

        report.page.add_inner_button('Show All', function() {
            frappe.query_report.set_filter_value('status', '');
            frappe.query_report.refresh();
        }, 'Quick Filters');
    }
};