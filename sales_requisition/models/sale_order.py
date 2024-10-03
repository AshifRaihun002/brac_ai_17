from odoo import models, fields, api, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    requisition_id = fields.Many2one('sales.requisition', string='Requisition No.',
                                     domain="""[('aisp_id', '=', partner_id), ('state', '=', 'approved')]""")
    payment_type = fields.Selection([('cash', 'Cash'), ('credit', 'Credit'), ('none', 'None')], string="Payment Type",
                                    required=True,)

    @api.onchange('requisition_id', 'partner_id')
    def _onchange_sales_requisition_id(self):
        for rec in self:
            if rec.requisition_id:
                rec.order_line = [[6, 0, []]]
                sale_order_lines = []
                for r_line in rec.requisition_id.requisition_line_ids:
                    sale_order_lines.append((0, 0, {
                        'product_id': r_line.product_id.id,
                        'product_uom_qty': r_line.product_qty,
                        'product_uom': r_line.product_uom_id.id,
                        'price_unit': r_line.price_unit,
                    }))

                rec.order_line = sale_order_lines
                rec.payment_type = rec.requisition_id.payment_type

            else:
                rec.order_line = [[6, 0, []]]

    @api.onchange('partner_id')
    def _onchange_partner_id_payment_type(self):
        self.ensure_one()
        self.requisition_id = None


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    requisition_line_id = fields.Many2one('sales.requisition.line', string='Requisition Line')