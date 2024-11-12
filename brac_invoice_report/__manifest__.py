# -*- coding: utf-8 -*-
{
    'name': "Invoice for BRAC",

    'summary': "Custom Invoice for BRAC",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.2',

    # any module necessary for this one to work correctly
    'depends': ['base', 'account', 'account_accountant', 'aisp_profile', 'joint_saving_scheme', 'brac_stock',
                'area_sales_center', 'advance_for_aisp'],

    # always loaded
    'data': [
        'report/customer_invoice_report.xml',
        'report/advance_report.xml'
    ],
    'license': 'LGPL-3'
}
