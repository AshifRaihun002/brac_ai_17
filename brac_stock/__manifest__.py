# -*- coding: utf-8 -*-
{
    'name': "Stock Management for BRAC",

    'summary': "This module is for managing inventory management",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.33',
    # any module necessary for this one to work correctly
    'depends': ['base', 'stock', 'sale_stock', 'account', 'web'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/warehouse_security.xml',
        'security/security_groups.xml',
        'data/mail_template.xml',
        'data/ir_cron_data.xml',
        'report/stock_report.xml',
        'report/brac_stock_balance_report.xml',
        'views/stock_location_view.xml',
        'views/res_config_settings_view.xml',
        'views/product_template_view.xml',
        'views/res_users_view.xml',
        'views/stock_warehouse.xml',
        'views/transfer_menu.xml',
        'views/stock_picking_view.xml',
        'wizard/stock_report_wizard_view.xml',
        'wizard/stock_balance_report_view.xml',
        'views/stock_quant_tree_view.xml'
    ],
    # only loaded in demonstration mode
    # 'demo': [
    #     'demo/demo.xml',
    # ],
    'license': 'LGPL-3'
}
