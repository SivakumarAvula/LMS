frappe.ui.form.on('Leave Balance', {

    onload: function(frm) {
        // ✅ Auto fill year on new form
        if (frm.is_new() && !frm.doc.year) {
            frm.set_value('year', new Date().getFullYear());
        }
    },

    employee_id: function(frm) {
        if (frm.doc.employee_id) {
            frappe.db.get_value(
                'Employee Details',
                frm.doc.employee_id,
                ['full_name', 'department'],
                function(data) {
                    if (data) {
                        frm.set_value('full_name', data.full_name);
                        frm.set_value('department', data.department);
                    }
                }
            );
        }
    },

    total_leaves: function(frm) {
        calculate_remaining(frm);
    },

    used_leave: function(frm) {
        calculate_remaining(frm);
    }
});

function calculate_remaining(frm) {
    let total = frm.doc.total_leaves || 0;
    let used = frm.doc.used_leave || 0;
    let remaining = total - used;
    if (remaining < 0) {
        frappe.msgprint({
            title: 'Invalid',
            message: '❌ Used leaves cannot exceed Total leaves',
            indicator: 'red'
        });
        frm.set_value('used_leave', 0);
        return;
    }
    frm.set_value('remaining_leaves', remaining);
}