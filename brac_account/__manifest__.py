{
    'name': "Brac Account",

    'summary': "Account Customization for brac",

    'description': """
        Account Customization for brac
    """,

    'author': "Mehedi Hasan",
    'website': "https://www.ergo-ventures.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.8',

    # any module necessary for this one to work correctly
    'depends': ['account', 'account_accountant', 'stock_account'],

    # always loaded
    'data': [

    ],
    # only loaded in demonstration mode
    'demo': [

    ],
    'license': 'LGPL-3',
}

