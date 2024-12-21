# -*- coding: utf-8 -*-
{
    "name": "Cheque Management",
    "summary": "Manage your cheques activities",
    "description": """
        Manage your cheques for payments and expenses (money requisitions).
    """,
    "author": "Farhan",
    "website": "https://www.mirinfosys.com",
    "category": "Accounting/Accounting",
    "version": "17.0.0.6",
    "depends": ["account", "account_check_printing", "vourcher_entry", "employee_iou"],
    # always loaded
    "data": [
        "security/cheque_groups.xml",
        "security/ir.model.access.csv",
        "security/cheque_security.xml",

        "data/cheque_sequence.xml",
        "data/account_payment_method.xml",
        "data/default_cheque_print_config.xml",
        "views/menu_items.xml",
        "views/cheque_info_views.xml",
        "views/cheque_receive_views.xml",
        "views/account_payment_view.xml",
        # "views/requisition_master_view.xml",
        "views/cheque_config_view.xml",
        "reports/report_account_payment_cheque.xml",
        "reports/report_cheque_print.xml",
        "views/debit_voucher_view.xml",
        "views/employee_iou_form.xml"
        # "reports/money_requisition_cheque.xml",
        # "data/mail_template.xml",
        # "data/mir_block_mail_template.xml",
        # "data/mir_concrete_mail_template.xml",
        # "data/ir_cron_data.xml",
        # "views/res_config_settings_views.xml",
    ],
    "sequence": 10,
    "installable": True,
    "application": True,
    "license": "LGPL-3",
}
