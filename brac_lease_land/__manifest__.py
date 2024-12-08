# -*- coding: utf-8 -*-
{
    'name': "Lease Land",

    'summary': "Maintain lease land related activities",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://mirinfosys.com/",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.18',

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal', 'brac_animal_profile', 'account_accountant', 'account', 'brac_account'],

    # always loaded
    'data': [
        'security/lease_land_groups.xml',
        'security/ir.model.access.csv',
        'data/cron_data.xml',
        'data/lease_land_sequence.xml',
        'data/mail_template.xml',
        'security/record_rules.xml',
        'views/lease_land_view.xml',
        'views/advance_to_third_party.xml',
        'views/account_move_view.xml',
        'wizard/sent_back_wizard_view.xml',
        'wizard/payment_wizard_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
