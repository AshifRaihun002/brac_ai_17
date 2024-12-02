from odoo import fields, models, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    cheque_mail = fields.Boolean(related='company_id.cheque_mail', string='Expiration of Bank Guarantee', readonly=False)
    cheque_mail_template_id = fields.Many2one(related='company_id.cheque_mail_template_id', readonly=False)


class ResCompany(models.Model):
    _inherit = 'res.company'

    cheque_mail = fields.Boolean(string='Cheque Mail', default=False)
    cheque_mail_template_id = fields.Many2one('mail.template', string='Cheque Mail',
                                              domain=[('model', '=', 'cheque.receive')])

