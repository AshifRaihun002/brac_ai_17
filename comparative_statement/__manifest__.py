# -*- coding: utf-8 -*-
{
    'name': "comparative_statement",

    'summary': " Comparative Statement",

    'description': """
    Comparative Statement
    """,

    'author': "MISL",
    'website': "https://www.comparative-statement.com",

    # for the full list
    'category': 'comparative_statement',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'mail', 'product', 'uom', 'account', 'brac_procurement'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/quotation_order_views.xml',
        'views/comparative_statement_views.xml',
        'views/menu_item_view.xml',
        'views/cs_quotation_order_vendor_view.xml',
        'data/cs_sequence.xml',
        'data/qo_sequence.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'comparative_statement/static/description/**/*',
        ],
    },
}

