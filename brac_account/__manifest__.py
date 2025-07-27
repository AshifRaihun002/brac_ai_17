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
    'version': '17.0.0.25',

    # any module necessary for this one to work correctly
    'depends': ['account', 'account_accountant', 'stock_account', 'portal', 'brac_animal_profile', 'purchase_stock',
                'stock_account', 'brac_production', 'brac_approval', 'brac_sale'],

    # always loaded
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/record_rules.xml',
        'data/sequence.xml',
        'report/debit_note_report.xml',
        'report/credit_note_report.xml',
        'views/debit_note_views.xml',
        'views/credit_note_views.xml',
        'views/bull_station_view.xml',
        'views/purchase_order_view.xml',
        'views/stock_warehouse_view.xml',
        'views/account_move.xml',
        'wizard/account_payment_register_view.xml',
        'views/account_payment_form.xml',
        # 'wizard/sent_back_wizard_view.xml'
        # 'views/res_config_settings.xml'
    ],
    # only loaded in demonstration mode
    'demo': [

    ],
    'license': 'LGPL-3',
}
