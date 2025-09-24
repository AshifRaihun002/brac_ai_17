# -*- coding: utf-8 -*-
{
    'name': "Brac Transfers",

    'summary': "This module allows you to manage transfers between ASC & BullStation warehouses.",

    'description': """
This module allows you to manage transfers between ASC & BullStation warehouses
    """,

    'author': "Mehedi Khan",
    'website': "https://www.mirinfosys.com",

    # for the full list
    'category': 'Inventory',
    'version': '17.0.1.9',

    # any module necessary for this one to work correctly
    'depends': ['base', 'product', 'stock', 'area_sales_center', 'brac_approval', 'brac_animal_profile', 'portal', 'account', 'brac_account'],

    # always loaded
    'data': [
        'security/brac_transfer_asc_access.xml',
        'security/ir.model.access.csv',
        'data/brac_transfer_sequence.xml',
        'views/brac_asc_transfer.xml',
        'views/asc_send_back.xml',
        'views/brac_bullstation_transfer.xml',
        'views/bullstation_send_back.xml',
        'views/res_config_settings_view.xml'
    ],

    'assets': {
        'web.assets_backend': [
            'comparative_statement/static/description/**/*',
        ],
    },
}
