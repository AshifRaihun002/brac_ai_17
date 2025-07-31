# -*- coding: utf-8 -*-
{
    'name': "Brac Sale",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Sale',
    'version': '17.0.0.21',

    # any module necessary for this one to work correctly
    'depends': ['base', 'stock','sale_management','joint_saving_scheme','sales_team', 'account', 'sale_stock', 'sales_requisition','insurance_premium'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/product_promotion.xml',
        'views/views.xml',
        'views/templates.xml',
        'views/sale_order_view.xml',
        'security/rules.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
