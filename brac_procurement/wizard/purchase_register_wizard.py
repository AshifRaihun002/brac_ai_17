from odoo import api, models, fields, _


class PurchaseRegister(models.Model):
    _name = 'purchase.register'
    _description = 'Purchase Register'

    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True)
    req_id = fields.Many2one('request.for.quotation', string='Request For Quotation')

    @api.model
    def print_purchase_register_report(self, *args, **kwargs):
        self.env.cr.execute("""select * from request_for_quotation inner join procurement_process on request_for_quotation.procurement_id = procurement_process.id""")
        results = self.env.cr.fetchall()
        for row in results:
            pass
        print('testing')
