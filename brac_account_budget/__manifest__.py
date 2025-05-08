# -*- coding: utf-8 -*-
{
    'name': "Brac Account Budget",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.9',

    # any module necessary for this one to work correctly
    'depends': ['base', 'account_budget', 'report_xlsx', 'portal', 'brac_animal_profile', 'brac_procurement'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/budget_account_head.xml',
        'views/budget_line.xml',
        'views/capex_budget.xml',
        'wizard/send_back_view.xml',

        'views/budget_menu.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
