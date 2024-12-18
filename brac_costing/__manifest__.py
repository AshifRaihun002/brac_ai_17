# -*- coding: utf-8 -*-
{
    'name': "Brac Costing",

    'summary': "This module is for managing costing.",

    'description': """
Long description of module's purpose
    """,

    'author': "Maisha",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',

    'version': '17.0.0.15',

    # any module necessary for this one to work correctly
    'depends': ['base', 'stock_landed_costs','mrp_account', 'brac_account', 'stock_landed_costs_analytic'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',

        'data/landed_cost_diff_data.xml',
         'views/mrp_bom_views.xml',
        'views/landed_cost_difference.xml',
        'views/mrp_production_views.xml',
        'views/product_views.xml'


    ],
    # only loaded in demonstration mode
    'demo': [
        # 'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
