# -*- coding: utf-8 -*-
{
    'name': "NCP",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.31',

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal', 'stock', 'brac_animal_profile', 'joint_saving_scheme', 'stock_account', 'brac_stock', 'report_xlsx'],

    # always loaded
    'data': [
        'security/ncp_groups.xml',
        'security/ir.model.access.csv',
        'data/ncp_sequence.xml',
        'report/damage_report_action.xml',
        'views/ncp_view.xml',
        'views/raw_material_adjustment_view.xml',
        'views/stock_move_line_view.xml',
        'views/semen_adjustment_view.xml',
        'views/approval_subtype_config.xml',
        'views/stock_picking_view.xml',
        'wizard/sent_back_wizard_view.xml',
        'wizard/damage_report_wizard_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}

