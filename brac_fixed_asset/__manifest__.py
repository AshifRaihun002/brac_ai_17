# -*- coding: utf-8 -*-
{
    'name': "BRAC Fixed Asset",

    'summary': "Fixed Asset management of BRAC Artificial Insemination",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.13',

    # any module necessary for this one to work correctly
    'depends': ['base', 'account', 'account_accountant', 'account_asset', 'brac_account', 'product'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/record_rules.xml',
        'data/sequence.xml',
        'views/account_asset_view.xml',
        'views/asset_wip.xml',
        'views/account_move_view.xml',
        'views/asset_transfer_view.xml',
        'views/product_product_view.xml',
        'wizard/account_asset_modify_wizard.xml'
    ],
    # only loaded in demonstration mode
    # 'demo': [
    #     'demo/demo.xml',
    # ],
    'license': 'LGPL-3',
}

