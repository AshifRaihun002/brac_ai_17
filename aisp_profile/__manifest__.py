# -*- coding: utf-8 -*-
{
    'name': "aisp_profile",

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
    'version': '17.0.0.46',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale', 'roadmap_conf', 'area_sales_center', 'sale_management', 'sales_team', 'hr',
                'brac_approval'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/ir_sequence_data.xml',
        'data/ir_cron_data.xml',

        'views/views.xml',
        'views/inherit_asc_view.xml',
        'views/inherit_report_view.xml',
        'views/inherit_sale_order_view.xml',
        'views/aisp_setting_view.xml',
        'views/aisp_zero_sales_views.xml',
        'wizard/zero_sell_wizard.xml',
        # 'views/inherit_sale_setting.xml',
        'views/templates.xml',
        'data/aisp_mail_template.xml',
        'wizard/send_back_view.xml',
        'wizard/stage_change_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
