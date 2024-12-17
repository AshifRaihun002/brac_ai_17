{
    'name': 'Brac Voucher Management',
    'version': '17.0.3.10',

    'category': 'Account',
    'sequence': 1,
    'summary': 'Manage Voucher Entry',
    'description': """Module for Brac AI Voucher Management.""",
    'author': 'Ashif',
    'depends': ['base', 'hr', 'mail', 'analytic', 'account_accountant', 'brac_animal_profile', 'brac_account'],
    'data': [
        'security/voucher_management_security.xml',
        'security/ir.model.access.csv',
        'security/ir.rule.xml',
        # 'wizard/iou_send_back_wizard_view.xml',
        'data/voucher_entry_seq.xml',
        # 'data/loan_ir_cron_data.xml',
        'report/voucher_entry_report_action.xml',
        'views/voucher_entry_view.xml',
        'wizard/voucher_send_back_view.xml',

        'report/credit_voucher_report.xml',
        'report/debit_voucher_report.xml',
        'report/transfer_voucher_report.xml',
        'report/journal_voucher_report.xml',

    ],
    'application': True,
}
