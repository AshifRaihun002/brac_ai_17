# -*- coding: utf-8 -*-
{
    'name': "AISP Loan",

    'summary': "This module is for brac aisp loan management",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.19',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale', 'account', 'aisp_profile',
                'brac_approval', 'sales_requisition', 'advance_for_aisp'],

    # always loaded
    'data': [
        'security/loan_groups.xml',
        'security/ir.model.access.csv',
        'security/rules.xml',
        'data/loan_sequence.xml',
        'views/aisp_loan_view.xml',
        'views/inherit_sales_requisition.xml',
        'views/account_move.xml',
        'views/sale_order.xml',
        'wizard/register_payment.xml',
        'wizard/send_back_view.xml',
        'wizard/loan_wizard.xml',
        'views/res_config.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3'
}
