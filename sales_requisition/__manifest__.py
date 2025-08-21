# -*- coding: utf-8 -*-
{
    'name': "sales_requisition",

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
    'version': '17.0.1.71',

    # any module necessary for this one to work correctly
    'depends': ['base', 'brac_approval', 'aisp_profile', 'sale_management', 'stock', 'brac_animal_profile',
                'joint_saving_scheme', 'quality_control', 'area_sales_center', 'brac_requisition', 'report_xlsx',
                'brac_production', 'hr', 'brac_stock', 'stock_account'],

    # always loaded
    'data': [
        'security/requisition_groups.xml',
        'security/requisition_security.xml',
        'security/ir.model.access.csv',
        'report/sales_requisition_report.xml',
        'report/damage_replacement_report.xml',
        'report/brac_weekly_sales_report.xml',

        'report/brac_custom_sales_report.xml',
        'report/sales_requisition_wizard_month_report.xml',
        'report/detailed_brac_monthly_custom_sales_wizard_report.xml',
        'report/sales_requisition_wizard_week_report.xml',

        'report/brac_evaporation_loss_report_wizard.xml',
        'report/semen_distribution_report.xml',
        'report/supply_chain_report.xml',

        'views/views.xml',
        'views/product_template_view.xml',
        'views/templates.xml',
        'views/distribution_view.xml',
        'views/warehouse_view.xml',
        'views/market_return.xml',
        'views/damage_replacement_view.xml',
        'views/stock_picking_view.xml',
        'views/distribution_line_view.xml',
        'data/sales_requisition_sequence.xml',
        'views/evaporation_loss_view.xml',
        'views/approval_view_inherit.xml',
        'views/hr_employee_view.xml',
        'views/material_consumption_view.xml',
        'views/inherit_product_product.xml',
        'views/area_sales_sales_center_view.xml',
        'views/damage_replace_bs_view.xml',
        'wizard/send_back_view.xml',
        'wizard/sale_order_wizard_view.xml',
        'wizard/sale_req_wizard_view.xml',
        'wizard/damage_replacement_wizard_view.xml',
        'wizard/evaporation_loss_wizard_view.xml',
        'views/inherit_sale_order.xml',
        'wizard/distribution_wizard_view.xml',
        'wizard/ln2_transfer_wizard_view.xml',
        'wizard/distribution_report_wizard_view.xml',
        'wizard/supply_chain_stock_report_wizard_view.xml',
        'wizard/supply_chain_evaporation_loss_wizard_view.xml',
        'wizard/vie_evaporation_loss_wizard_view.xml',
        'wizard/da_evaporation_loss_report.xml',
        'wizard/national_stock_report_view.xml',
        "wizard/national_semen_stock_report_detail.xml"
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
