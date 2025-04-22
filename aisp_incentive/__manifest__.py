# -*- coding: utf-8 -*-
{
    'name': "aisp_incentive",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "MISL",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.15',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale_management', 'area_sales_center', 'aisp_profile', 'account', 'report_xlsx', 'sales_team',
                'sale_management'],

    # always loaded
    'data': [
        'security/incentive_groups.xml',
        # 'security/incentive_security.xml',
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/inherit_res_config_view.xml',
        'views/incentive_slab_config.xml',
        'views/inherit_product.xml',
        'views/templates.xml',
        'data/ir_sequence_data.xml',
        'report/aisp_incentive_report.xml',

        'wizard/send_back_view.xml',
        'wizard/incentive_wizard_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
