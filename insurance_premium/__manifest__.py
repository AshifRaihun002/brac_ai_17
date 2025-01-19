# -*- coding: utf-8 -*-
{
    'name': "insurance_premium",

    'summary': "Maintain BRAC's AISP Insurance Premium",

    'description': """
Maintain BRAC's AISP Insurance Premium
    """,

    'author': "Mir Info Systems",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.12',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale_management', 'product', 'account', 'aisp_profile'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/views.xml',
        'views/inherit_product.xml',
        'views/inherit_sale_order.xml',
        'views/inherit_sale_setting.xml',
        'views/inherit_account_move.xml',
        'views/inherit_aisp_view.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
