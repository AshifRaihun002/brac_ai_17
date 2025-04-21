# -*- coding: utf-8 -*-
{
    'name': "Sales Budget",

    'summary': "This module is for managing sales budgets.",

    'description': """
Long description of module's purpose
    """,

    'author': "Maisha",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',

    'version': '17.0.0.12',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale', 'brac_sale', 'brac_account_budget'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        # 'views/menus.xml',
        'views/sales_budget_view.xml',
        'wizard/sales_budget_wizard_view.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        # 'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
