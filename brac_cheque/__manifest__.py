# -*- coding: utf-8 -*-
{
    'name': "Dynamic Cheque Print Management",

    'summary': "This module is for managing all kinds cheques.",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",
    'category': 'Uncategorized',

    'version': '17.0.0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal', 'account', 'account_accountant'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'report/report_cheque_print.xml',
        'views/cheque_config_view.xml',
        'views/account_payment_view.xml'
    ],
    'license': 'LGPL-3',
}
