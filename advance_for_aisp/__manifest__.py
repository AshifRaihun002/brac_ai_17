# -*- coding: utf-8 -*-
{
    'name': "advance_for_aisp",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "Mir Info Systems",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '17.0.0.23',

    # any module necessary for this one to work correctly
    'depends': ['area_sales_center', 'aisp_profile', 'base', 'account', 'sale', 'sale_management', 'brac_approval',
                'sales_requisition', 'calendar', 'report_xlsx'],

    # always loaded
    'data': [
        'security/advance_groups.xml',
        'security/ir.model.access.csv',
        'security/rules.xml',
        'views/views.xml',
        'views/advance_return_views.xml',
        'views/adjustment_view.xml',
        'views/inherit_sales_requisition.xml',
        'views/templates.xml',
        'data/advance_sequence.xml',
        'report/monthly_advance_wizard_report.xml',

        # 'wizard/send_back_view.xml',
        'wizard/adjustment_wizard_views.xml',
        'views/inherit_account_move.xml',
        'views/res_partner_views.xml',
        'views/inherit_res_setting.xml',
        'wizard/advance_report_wizard_view.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
