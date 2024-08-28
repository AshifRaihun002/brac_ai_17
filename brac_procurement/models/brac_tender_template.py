from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime
from odoo.tools.translate import html_translate


class BracTenderTemplate(models.Model):
    _name = 'brac.tender.template'
    _inherit = ['mail.thread']
    _description = 'Brac Tender Template'




    name = fields.Char(string='Reference', required=True, copy=False)

    tender_template_type = fields.Selection([
            ('qm', "QM"),
            ('ltm', "LTM"),
            ('dd', "DD"),
            ('dp', "DP"),
            ('fp', "FP"),
        ], default='ltm', string="Template Type", required=True)


    brac_template = fields.Html( translate=html_translate, string='Template Content', default='', sanitize_style=True)

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=False,
        index=True,
        copy=False
    )

