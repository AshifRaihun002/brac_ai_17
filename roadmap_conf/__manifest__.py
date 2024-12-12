{
    'name': "roadmap_conf",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.20',

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr', 'brac_animal_profile', 'stock'],

    # always loaded
    'data': [
        'data/ir_sequence_data.xml',
        'security/roadmap_groups.xml',
        # 'security/roadmap_record_rules.xml',
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/templates.xml',
        'wizard/bull_changing_view.xml',
        'views/animal_profile_inherit.xml',
        'views/stock_quant_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3'
}
# -*- coding: utf-8 -*-
