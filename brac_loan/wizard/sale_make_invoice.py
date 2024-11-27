from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleMakeInvoice(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def _create_invoices(self, sale_orders):
        if len(sale_orders) > 1:
            if len(sale_orders.mapped('loan_id')) > 1:
                raise ValidationError(_('Please select only sale Order as these orders have loan items'))
        invoice = super()._create_invoices(sale_orders)

        loan_ids = sale_orders.mapped('loan_id')
        if len(loan_ids) == 1 and not loan_ids[0].invoice_id:
            invoice.write({'loan_id': loan_ids[0].id})
            loan_ids[0].write({'invoice_id': invoice.id})
        return invoice
