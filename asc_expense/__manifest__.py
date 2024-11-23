# -*- coding: utf-8 -*-


{
    'name': "ASC Expense",

    'summary': "BRAC Area Sales Center Expense",

    'description': """
        BRAC Area Sale Center Expense management
    """,

    'author': "Mir Info Systems",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.21',

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr_expense', 'area_sales_center'],

    # always loaded
    'data': [
        'views/hr_expense_views.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
