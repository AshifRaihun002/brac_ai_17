{
    'name': 'Brac Voucher Management',
    'version': '1.0',
    'category': 'Account',
    'sequence': 1,
    'summary': 'Manage Voucher Entry',
    'description': """Module for Brac AI Voucher Management.""",
    'author': 'Ashif',
    'depends': ['base', 'hr', 'mail', 'analytic', 'account',],
    'data': [
        'security/voucher_management_security.xml',
        'security/ir.model.access.csv',
        # 'wizard/iou_send_back_wizard_view.xml',
        'data/voucher_entry_seq.xml',
        # 'data/loan_ir_cron_data.xml',
        'views/voucher_entry_view.xml',
        # 'report/employee_loan_management_report_template.xml',
        # 'report/report_loan_summary.xml',
        # 'report/loan_report_action.xml',
        # 'views/employee_loan_management_line_views.xml',

    ],
    'application': True,
}
