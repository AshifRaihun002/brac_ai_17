# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Odoo 17 Procurement Plan',
    'version': '17.0.1.3',
    'category': 'Procurement',
    'summary': ' Procurement Plan in Odoo 17',
    'description': 'Procurement Plan in Odoo 17',
    'sequence': '1',
    'author': 'Ashif Raihun',
    'maintainer': 'MISL',
    'license': 'LGPL-3',
    'depends': ['base','mail','sale','product','account'],
    'data': [
        'security/procurement_security.xml',
        'security/ir.model.access.csv',
        'security/ir.rule.xml',
        'views/procurment_view.xml',
        'data/procurement_plan_seq.xml',
    ],

}
