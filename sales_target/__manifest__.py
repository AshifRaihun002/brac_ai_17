# -*- coding: utf-8 -*-
{
    'name': "sales_target",

    'summary': "Brac Sale Target and analysis",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',

    'version': '17.0.0.26',

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr', 'area_sales_center', 'sale', 'aisp_profile', 'digest', 'account_accountant',
                'brac_approval', 'stock', 'report_xlsx', 'sales_team'],

    # always loaded
    'data': [
        'security/target_groups.xml',
        'security/ir.model.access.csv',
        'security/target_record_rules.xml',
        'data/ir_sequence_data.xml',
        'report/aisp_target_report.xml',

        # 'report/asc_sales_report.xml',
        # 'report/aisp_target_achivement_report.xml',
        'report/sales_target_achieve_wizard_report.xml',
        'report/asc_asm_wise_target_achieve_wizard_report.xml',
        'report/product_wise_asc_target_achieve_wizard_report.xml',
        'report/weekly_asc_target_achieve_wizard_report.xml',
        'report/weekly_aisp_target_achieve_wizard_report.xml',
        'views/views.xml',
        'views/templates.xml',
        'views/revise_view.xml',
        'wizard/send_back_view.xml',
        'wizard/sales_target_wizard_views.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
