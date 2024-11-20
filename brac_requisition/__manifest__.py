# -*- coding: utf-8 -*-
{
    'name': "Requisition Management of BRAC",

    'summary': "This module is for managing the requisition process of BRAC",

    'description': """
Long description of module's purpose
    """,

    'author': "Mir Info Systems",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.2',

    # any module necessary for this one to work correctly
    'depends': ['base'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/menu.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}

