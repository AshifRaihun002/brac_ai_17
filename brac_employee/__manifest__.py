# -*- coding: utf-8 -*-
{
    'name': "Brac Employee Signature",

    'summary': "This module helps users to manage signature for each models.",

    'description': """
This module helps users to manage signature for each models.
    """,

    'author': "MILS",
    'website': "https://www.misl.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Extra Tools',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr'],

    # always loaded
    'data': [
        'views/hr_employee_views.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'images': ['static/description/banner.gif'],
    'application': True,
}
