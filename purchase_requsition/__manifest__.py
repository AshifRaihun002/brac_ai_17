# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Brac Purchase Requisition',
    'version': '17.0.1.2',
    'category': 'Purchase',
    'summary': ' Purchase Requisition in Odoo 17',
    'description': 'Purchase Requisition in Odoo 17',
    'sequence': '1',
    'author': 'Ashif Raihun',
    'maintainer': 'MISL',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'sale', 'account'],
    'data': [
        'security/purchase_requisition_security.xml',
        'security/ir.model.access.csv',
        'security/ir.rule.xml',

        'wizard/send_back_note.xml',
        'wizard/req_to_rfq_view.xml',
        'wizard/req_wizard_view.xml',

        'data/purchase_requisition_seq.xml',
        'data/req_approval_process.xml',
        'data/server_action.xml',
        'views/purchase_requisition_view.xml',
        'report/report_purchase_requisition.xml',  # QWeb template file
        'report/purchase_requisition_action.xml',  # Report action file
    ],

    'assets': {
        'web.assets_backend': [
            'purchase_requsition/static/description/**/*',
        ],
    },
}
