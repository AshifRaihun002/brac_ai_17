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
        'data/cs_sequence.xml',
        'data/qo_sequence.xml',
        'security/ir.model.access.csv',
        'wizard/price_negotiation.xml',
        'views/res_framework_agreement.xml',
        'views/quotation_order_views.xml',
        'views/comparative_statement_views.xml',
        'views/menu_item_view.xml',
        'views/cs_quotation_order_vendor_view.xml',
        'views/request_for_quotation.xml',
        'views/cs_send_back.xml',
        'report/comparative_statement_action.xml',
        'report/comparative_statement_report_template.xml',
        'views/purchase_order.xml'
    ],

    'assets': {
        'web.assets_backend': [
            'comparative_statement/static/description/**/*',
        ],
    },
}
