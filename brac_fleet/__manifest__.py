# -*- coding: utf-8 -*-
{
    'name': "Fleet Management for BRAC",

    'summary': "Maintaining cost per KM for each Car",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.10',

    # any module necessary for this one to work correctly
    'depends': ['base', 'fleet', 'account', 'account_accountant', 'hr', 'brac_approval', 'stock'],

    # always loaded
    'data': [
        'security/cost_maintenance_groups.xml',
        'security/ir.model.access.csv',
        'data/cost_maintenance_sequence.xml',
        'data/fleet_cron_data.xml',
        'data/mail_template.xml',
        'views/cost_maintenance_view.xml',
        'views/account_move_view.xml',
        'views/product_template_view.xml',
        'views/fleet_vehicle_view.xml',
        'wizard/sent_back_wizard_view.xml',
        'wizard/cost_maintenance_wizard_view.xml',
        'report/cost_maintenance_report.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3'
}

