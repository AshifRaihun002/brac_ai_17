# -*- coding: utf-8 -*-
{
    'name': "joint_saving_scheme",

    'summary': "Joint saving scheme management",

    'description': """
Joint saving scheme management
    """,

    'author': "Mir Info Systems",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.38',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale_management', 'aisp_profile', 'account'],

    # always loaded
    'data': [
        'data/jss_activation_cron.xml',
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/views.xml',
        'wizard/send_back_view.xml',
        'views/templates.xml',
        'views/jss_view.xml',
        'views/view_jss_payment.xml',
        'views/jss_rule_view.xml',
        'views/jss_interest_calculation_view.xml',
        'views/inherit_aisp_view.xml',
        'views/inherit_aisp_tree_view.xml',
        'views/inherit_sale_order.xml',
        'views/inherit_product.xml',
        'views/inherit_account_move.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
