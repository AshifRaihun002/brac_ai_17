# -*- coding: utf-8 -*-


{
    'name': "area_sales_center",

    'summary': "BRAC Area Sale Center management",

    'description': """
BRAC Area Sale Center management
    """,

    'author': "Mir Info Systems",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.28',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale_management', 'roadmap_conf', 'stock', 'hr', 'brac_employee'],

    # always loaded
    'data': [
        'security/asc_groups.xml',
        'security/asc_security.xml',
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/inherit_roadmap_view.xml',
        'views/inherit_sale_order.xml',
        'views/templates.xml',
        'data/ir_sequence_data.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
