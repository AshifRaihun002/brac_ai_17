{
    'name': 'Employee IOU Management',
    'version': '17.0.0.4',
    'category': 'Human Resources',
    'sequence': 1,
    'summary': 'Manage Employee IOU',
    'description': """Module for Employee Loan Management.""",
    'author': 'Your Name',
    'depends': ['base', 'hr', 'mail', 'analytic', 'account','brac_employee'],
    'data': [
        'security/iou_management_security.xml',
        'security/ir.model.access.csv',
        'wizard/iou_send_back_wizard_view.xml',
        'data/loan_management_seq.xml',
        # 'data/loan_ir_cron_data.xml',
        'views/iou_management_view.xml',
        # 'report/employee_loan_management_report_template.xml',
        # 'report/report_loan_summary.xml',
        # 'report/loan_report_action.xml',
        # 'views/employee_loan_management_line_views.xml',

    ],
    'application': True,
}
