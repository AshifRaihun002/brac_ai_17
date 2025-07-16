# -*- coding: utf-8 -*-
{
    'name': "Animal Profile",

    'summary': "This module is for managing all kinds of animal profiles.",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.mirinfosys.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',

    'version': '17.0.0.87',

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal', 'purchase', 'hr', 'sale', 'sale_management', 'brac_approval', 'stock',
                'account_accountant', 'brac_stock', 'report_xlsx', 'account', 'account_asset'],

    # always loaded
    'data': [
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'security/record_rules.xml',
        'data/animal_profile_sequence.xml',
        'data/health_sequences.xml',
        'data/deworming_vaccination_mail_template.xml',
        'data/breeding_mail_template.xml',
        'data/animal_cron_data.xml',
        'report/animal_quarantine_report.xml',
        'report/bull_mother_animal_status_report.xml',
        'report/calve_summary_report.xml',
        'report/herd_health_report.xml',
        'report/milk_production_month_day_report.xml',
        'report/calf_report.xml',
        'report/pedigree_bull_report.xml',

        'report/breeding_animal_present_status_wizard_report.xml',
        'views/menu.xml',
        'views/breed_configurations_view.xml',
        'views/species_configurations_view.xml',
        'views/disposal_method_configurations_view.xml',
        'views/heat_sync_configurations_view.xml',
        'views/shed_configurations_view.xml',
        'views/animal_profile_view.xml',
        'views/health_view.xml',
        'views/embryo_transfer_view.xml',
        'views/culling_view.xml',
        'views/purchase_order.xml',
        'views/blood_configuration_view.xml',
        'views/product_template_view.xml',
        'views/bull_station_view.xml',
        'views/breeding_view.xml',
        'views/name_approval_view.xml',
        'wizard/sent_back_wizard_view.xml',
        'views/res_config.xml',
        'views/feed_planning_view.xml',
        'views/feed_delivery_view.xml',
        'views/production_lot_form.xml',
        'views/stock_warehouse_view.xml',
        'views/milk_production_view.xml',
        'wizard/stage_change_view.xml',
        'wizard/quarantine_report_wizard_view.xml',
        'wizard/bull_mother_animal_status_wizard_view.xml',
        'wizard/calf_summary_report_wizard_view.xml',
        'wizard/herd_health_report_view.xml',
        'views/stock_picking_view.xml',
        'wizard/milk_prod_report_view.xml',
        'wizard/culling_wizard_view.xml',
        'wizard/breeding_animal_present_status_wizard_view.xml',
        'wizard/health_card_wizard_view.xml',
        'wizard/breeding_animal_information_wizard_view.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'license': 'LGPL-3',
}
