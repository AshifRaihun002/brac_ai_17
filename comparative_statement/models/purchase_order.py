from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    quotation_order_id = fields.Many2one('cs.quotation.order')

    @api.onchange('quotation_order_id')
    def onchange_quotation_order_id(self):

        for rec in self:
            if rec.quotation_order_id:
                rec.order_line = [[6, 0, []]]
                rec.order_line = [(0, 0, {
                    'lot_id': line.lot_id.id,
                    'requisition_line_id': next((
                        rfq_line.requisition_line_id.id for rfq_line in rec.quotation_order_id.rfq_id.line_ids
                        if line.product_id.id == rfq_line.product_id.id), False),
                    'product_id': line.product_id.id,
                    # 'specification': line.specification,
                    'product_qty': line.product_qty,
                    'product_uom': line.unit_of_measure.id,
                    'price_unit': line.price_unit,
                    'local_currency_id': line.local_price_unit_currency_id.id,
                    'foreign_currency': line.foreign_price_unit,
                    'foreign_currency_id': line.foreign_price_unit_currency_id.id,
                    'foreign_price_subtotal': line.foreign_price_subtotal,
                    'name': line.specification,
                    'quotation_line_id': line.id
                }) for line in rec.quotation_order_id.qo_vender_ids if line.is_award is True]

    def _check_quotation_award_status(self):
        """Check if any purchase order line is linked to a non-awarded quotation line,
        and ensure the procurement method is 'quotation_method'."""

        for rec in self:
            # Check if the procurement method is 'quotation_method'
            if not (rec.quotation_order_id and rec.quotation_order_id.procurement_method == 'quotation_method'):
                continue
            for line in rec.order_line:
                # Check if the line is linked to a quotation and if it's not awarded
                if line.quotation_line_id.is_award is False:
                    raise ValidationError(
                        _(
                            "The line for the product '%s' is not awarded in the "
                            "quotation order and cannot be added to the purchase order."
                        ) % line.product_id.display_name
                    )

    def write(self, vals):
        """Override the write method to add validation."""
        res = super(PurchaseOrder, self).write(vals)
        self._check_quotation_award_status()  # Check award status before saving
        return res


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    quotation_line_id = fields.Many2one('cs.quotation.order.vendor')
    procurement_line_id = fields.Many2one('procurement.process.line', string= "procurement line")

    @api.onchange('foreign_currency')
    def onchange_foreign_price_subtotal(self):
        for line in self:
            if line.framework_agreement_line_id or line.quotation_line_id:
                line.foreign_price_subtotal = line.product_qty * line.foreign_currency
                continue
            line.price_unit = line.order_id.local_currency * line.foreign_currency
            line.foreign_price_subtotal = line.product_qty * line.foreign_currency
            # for local currency
            line.local_currency_id = line.order_id.local_currency_id.id
            # for foreign currency
            line.foreign_currency_id = line.order_id.foreign_currency_id.id

    @api.constrains('requisition_line_id', 'price_unit', 'product_qty', 'price_subtotal')
    def _check_qo_amount(self):
        for rec in self:
            if not rec.quotation_line_id:
                continue
            if rec.price_unit > rec.quotation_line_id.price_unit:
                raise ValidationError(_(
                    'Po Unit price can not be bigger than Quotation Order unit price. Reference: {}'.format(
                        rec.product_id.display_name)
                ))

    @api.onchange('quotation_line_id', 'product_id')
    def _onchange_quotation_line_id(self):
        for rec in self:
            if rec.quotation_line_id:
                rec.price_unit = rec.quotation_line_id.price_unit
                rec.product_qty = rec.quotation_line_id.product_qty

    @api.onchange('product_id')
    def onchange_product_id(self):
        super(PurchaseOrderLine, self).onchange_product_id()
        self._onchange_quotation_line_id()
        self._onchange_requisition_line_id()

    @api.depends('product_qty', 'product_uom', 'company_id', 'quotation_line_id', 'framework_agreement_line_id', 'requisition_line_id')
    def _compute_price_unit_and_date_planned_and_name(self):
        super()._compute_price_unit_and_date_planned_and_name()
        self._onchange_quotation_line_id()
        self._onchange_requisition_line_id()




    @api.onchange('requisition_line_id','product_id')
    def _onchange_requisition_line_id(self):
        for rec in self:
            if rec.requisition_line_id and rec.order_id.procurement_method == 'direct_purchase':
                rec.price_unit = rec.requisition_line_id.price_unit
                rec.product_qty = rec.requisition_line_id.product_uom_qty

    # @api.onchange('product_id')
    # def onchange_product_id(self):
    #     super(PurchaseOrderLine, self).onchange_product_id()
    #     self._onchange_requisition_line_id()

    # @api.depends('product_uom_qty', 'product_uom', 'company_id', 'requisition_line_id')
    # def _compute_price_unit_and_date_planned_and_name(self):
    #     super()._compute_price_unit_and_date_planned_and_name()
    #     self._onchange_requisition_line_id()
