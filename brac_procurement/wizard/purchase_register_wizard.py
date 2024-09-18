from odoo import api, models, fields, _


class PurchaseRegister(models.Model):
    _name = 'purchase.register'
    _description = 'Purchase Register'

    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True)
    req_id = fields.Many2one('request.for.quotation', string='Request For Quotation')

    @api.model
    def print_purchase_register_report(self, *args, **kwargs):
        self.env.cr.execute(
            """
            SELECT * from request_for_quotation 
            INNER JOIN procurement_process 
            ON request_for_quotation.procurement_id = procurement_process.id
            """
        )
        results = self.env.cr.fetchall()
        column_names = [desc[0] for desc in self.env.cr.description]  # Extracting column names

        data = []
        for row in results:
            row_dict = dict(zip(column_names, row))
            data.append(row_dict)

        context = {
            'data': data,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'req_id': self.req_id.name
        }
        # Call the report action and pass the context
        return self.env.ref('brac_procurement.action_purchase_register_report_template').report_action(self, data=context)
