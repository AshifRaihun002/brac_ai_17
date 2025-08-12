# -*- coding: utf-8 -*-
{
    'name': "Production",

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
    'version': '17.0.0.51',

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal', 'mrp', 'brac_animal_profile', 'quality_control', 'quality_mrp', 'report_xlsx', 'brac_account_budget', 'joint_saving_scheme', 'brac_stock'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/production_groups.xml',
        'security/record_rules.xml',
        'data/other_qc_mail_tmeplate.xml',
        'data/ir_sequence.xml',
        'data/ir_cron_data.xml',

        'report/bull_wise_monthly_production_report.xml',
        'report/production_budget_monthly_report.xml',
        'report/breed_wise_monthly_production_report.xml',
        'report/straw_loss_report.xml',
        'report/straw_use_report.xml',
        'report/straw_use_date_report.xml',
        'report/lab_stock_report.xml',

        'views/production_grouping.xml',
        'views/production_planning.xml',
        'views/mrp_production_view.xml',
        'views/quality_check_view.xml',
        'views/production_budget.xml',
        'views/brac_qc_view.xml',
        'views/animal_profile_view.xml',
        'wizard/breed_wise_wizard_view.xml',
        'wizard/send_back_view.xml',
        'wizard/production_budget_wizard_view.xml',
        'wizard/straw_loss_wizard_view.xml',
        'wizard/straw_user_wizard_view.xml',
        'wizard/lab_stock_report_wizard_view.xml',
        'wizard/bull_wise_lab_stock_report_view.xml',
        'wizard/breed_wise_monthly_production.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3'
}
