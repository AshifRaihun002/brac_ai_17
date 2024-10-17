from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    lc_id = fields.Many2one(
        "letter.credit",
        string="L/C",
        index=True,
        domain="[('company_id', '=?', company_id), ('state', 'in', ('confirm', 'approve'))]",
        ondelete="cascade",
        check_company=True,
        invisible=True,
    )

    custom_requisition_id = fields.Many2one('brac.purchase.requisition', string='Requisition Id', readonly= True, tracking=True)

    @api.constrains(
        "custom_requisition_id", "lc_id", "order_line", "order_line.product_id", "state"
    )
    def _check_requisition_line(self):
        for po in self:
            # Validate custom_requisition_id and lc_id
            if po.lc_id and po.custom_requisition_id:
                if po.lc_id.requisition_id != po.custom_requisition_id:
                    raise ValidationError(
                        _("You can only create an L/C for the same requisition.")
                    )

            if po.lc_id:
                extra_products = po.order_line.filtered(
                    lambda line: line.product_id.id not in po.lc_id.lc_lines.product_id.ids
                )
                if extra_products:
                    raise ValidationError(
                        _(
                            f"The following products are not part of the L/C: \n {extra_products.mapped('display_name')}"
                        )
                    )

                if po.custom_requisition_id:
                    qty_exceeded = po.order_line.filtered(
                        lambda line: line.product_qty
                        > po.lc_id.lc_lines.filtered(
                            lambda rec: rec.requisition_line_id
                            == line.requisition_line_id
                        ).product_qty
                    )
                    if qty_exceeded:
                        raise ValidationError(
                            _(
                                f"The following products qty are exceeded from the L/C: \n {qty_exceeded.mapped('display_name')}"
                            )
                        )
                else:
                    qty_exceeded = po.order_line.filtered(
                        lambda line: line.product_qty
                        > po.lc_id.lc_lines.filtered(
                            lambda rec: rec.product_id.id == line.product_id.id
                        ).product_qty
                    )
                    if qty_exceeded:
                        raise ValidationError(
                            _(
                                f"The following products qty are exceeded from the L/C: \n {qty_exceeded.mapped('display_name')}"
                            )
                        )
            elif po.custom_requisition_id:
                qty_exceeded = po.order_line.filtered(
                    lambda line: line.product_qty
                    > line.requisition_line_id.remaining_qty
                )
                if qty_exceeded:
                    raise ValidationError(
                        _(
                            f"The following products qty are exceeded from the requisition: \n {qty_exceeded.mapped('display_name')}"
                        )
                    )

    @api.constrains("custom_requisition_id", "lc_id", "order_line", "state")
    def _check_po_lines(self):
        for po in self:
            if po.custom_requisition_id:
                without_req_lines = po.order_line.filtered(
                    lambda line: not line.requisition_line_id
                )
                if without_req_lines:
                    raise ValidationError(
                        _(
                            f"The Product line must have a custom requisition line id. \n {without_req_lines.mapped('product_id.display_name')}"
                        )
                    )

    @api.onchange("lc_id")
    def _onchange_lc_id(self):
        lc = self.lc_id
        if not lc:
            return

        if lc.state == "done":
            raise ValidationError(_("L/C is already done."))

        partner = self.partner_id or lc.partner_id
        payment_term = partner.property_supplier_payment_term_id
        currency = partner.property_purchase_currency_id or lc.company_id.currency_id

        self.custom_requisition_id = lc.requisition_id
        self.partner_id = partner.id
        self.payment_term_id = payment_term.id
        self.company_id = lc.company_id.id
        self.currency_id = currency.id
        self.picking_type_id = lc.warehouse_id.in_type_id.id

        if not self.origin or lc.name not in self.origin.split(", "):
            self.origin = f"{self.origin}, {lc.name}" if self.origin else lc.name

        self.notes = lc.description
        self.date_order = lc.date_end or fields.Datetime.now()

        POL = self.env["purchase.order.line"]
        order_lines = [
            (
                0,
                0,
                dict(
                    POL._prepare_purchase_order_line(
                        line.product_id,
                        line.product_qty - line.ordered_qty,
                        line.product_uom,
                        lc.company_id,
                        lc,
                        self,
                    ),
                    **{
                        "requisition_line_id": line.requisition_line_id.id
                        if line.requisition_line_id else False,
                        "date_planned": lc.requisition_id.date_required
                        if lc.requisition_id else False,
                        "product_qty": line.product_qty,
                        "product_uom": line.product_uom,
                    }
                ),
            )
            for line in lc.lc_lines
            if (line.product_qty - line.ordered_qty) > 0
        ]

        self.order_line = [(6, 0, [])]
        self.order_line = order_lines

    # @api.onchange("custom_requisition_id")
    # def onchange_custom_requisition_id(self):
    #     super(PurchaseOrder, self).onchange_custom_requisition_id()
    #     if self.lc_id:
    #         self._onchange_lc_id()

    @api.onchange("custom_requisition_id")
    def onchange_custom_requisition_id(self):
        # You don't need to call super() since the parent doesn't have this method.
        if self.lc_id:
            self._onchange_lc_id()

    def button_confirm(self):
        if self.lc_id and self.lc_id.state == "done":
            raise ValidationError(_("L/C is already done."))

        res = super().button_confirm()
        po_with_lc_approved = self.filtered(
            lambda po: po.lc_id and po.lc_id.state == "confirm"
        )
        if po_with_lc_approved:
            po_with_lc_approved.lc_id.write({"state": "approve"})

        return res

    def button_cancel(self):
        if self.lc_id and self.lc_id.state == "done" and self.state in ("done", "purchase"):
            raise ValidationError(_("L/C is already done."))

        res = super().button_cancel()
        po_with_lc = self.filtered(lambda po: po.lc_id)
        if po_with_lc:
            po_with_lc.lc_id._compute_purchase_related()

        return res


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    # requisition_line_id = fields.Many2one('brac.purchase.requisition.line', string='Requisition Line id', readonly=True, tracking=True)

    @api.constrains("product_id", "order_id.state")
    def _check_product_qty(self):
        for line in self:
            lc = line.order_id.lc_id
            if not lc:
                continue
            if line.requisition_line_id:
                if line.product_qty > line.requisition_line_id.remaining_qty:
                    raise ValidationError(
                        _(
                            "The product qty must be less than the requisition remaining qty."
                        )
                    )
                if lc:
                    lc_line = lc.lc_lines.filtered(
                        lambda rec: rec.requisition_line_id
                        == line.requisition_line_id
                    )
                    if line.product_qty > (lc_line.product_qty - lc_line.ordered_qty):
                        raise ValidationError(
                            _(
                                "The product qty must be less than the L/C remaining qty."
                            )
                        )