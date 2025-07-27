from cgitb import reset

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    brac_contribution_jss = fields.Float(string='BRAC Contribution to JSS',
                                         store=True, readonly=True)
    aisp_contribution_jss = fields.Float(
        string='AISP Contribution to JSS',
        store=True  # Consider if you need to store this for reporting purposes
    )
    number_of_semen = fields.Integer(string='Number of Semen', store=True, readonly=True)
    amount_of_semen_sales = fields.Integer(string='Amount of Semen Sales',
                                           store=True, readonly=True)
    is_aisp = fields.Boolean(string='Is AISP', related='partner_id.is_aisp')

    def _compute_aisp_contribution_jss(self):
        for order in self:
            eligible_products_count = sum(
                line.product_uom_qty for line in order.order_line if line.product_id.is_eligible_jss
            )
            amount_of_eligible_products = sum(
                line.price_subtotal for line in order.order_line if line.product_id.is_eligible_jss
            )
            order.number_of_semen = eligible_products_count
            order.amount_of_semen_sales = amount_of_eligible_products
            if order.partner_id.eligible_for_jss and order.state != 'cancel':

                aisp_contributed_jss = self.env['ir.config_parameter'].sudo().get_param(
                    'joint_saving_scheme.aisp_contributed_jss')
                brac_contributed_jss = self.env['ir.config_parameter'].sudo().get_param(
                    'joint_saving_scheme.brac_contributed_jss')

                order.aisp_contribution_jss = eligible_products_count * float(aisp_contributed_jss)
                order.brac_contribution_jss = eligible_products_count * float(brac_contributed_jss)

            else:
                order.aisp_contribution_jss = 0
                order.brac_contribution_jss = 0

    def action_confirm(self):
        # First, call the super method to ensure the normal confirmation process occurs

        # Search for the JSS_contribution_of_AISP product
        jss_product_id = self.env['ir.config_parameter'].sudo().get_param(
            'joint_saving_scheme.jss_product_id')

        aisp_contributed_jss = self.env['ir.config_parameter'].sudo().get_param(
            'joint_saving_scheme.aisp_contributed_jss')
        product = self.env['product.product'].sudo().search([('id', '=', int(jss_product_id))])
        # product.list_price = float(brac_contributed_jss)
        # Add a sale order line with this product
        for order in self:
            # Calculate the quantity or any other attributes needed for the new line
            # Assuming the quantity and other attributes are predefined or calculated somehow:
            # quantity = 10 # Placeholder for actual calculation logic
            lines = order.order_line.filtered(lambda line: line.is_jss_line)
            if lines:
                raise ValidationError("JSS line already exists for this order.")
            if order.partner_id.eligible_for_jss and jss_product_id and int(aisp_contributed_jss) > 0:
                total_jss_quantity = sum(line.product_uom_qty for line in order.order_line if line.is_eligible_jss)
                if total_jss_quantity > 0:
                    self.env['sale.order.line'].create({
                        'order_id': order.id,
                        'product_id': product.id,
                        'product_uom_qty': total_jss_quantity,
                        'price_unit': float(aisp_contributed_jss),
                        'tax_id': [(6, 0, [])],
                        'is_jss_line': True
                    })

        res = super(SaleOrder, self).action_confirm()
        self._compute_aisp_contribution_jss()
        for order in self:
            order.partner_id._compute_eligible_for_jss()

        return res

    def action_cancel(self):
        result = super().action_cancel()
        for order in self:
            not_cancel_invs=order.invoice_ids.filtered(lambda inv: inv.state != 'cancel')
            if not_cancel_invs.ids:
                raise ValidationError('Please cancel the invoices before order cancellation')
            order._compute_aisp_contribution_jss()
            order.partner_id._compute_eligible_for_jss()
            # order.order_line.filtered(lambda ol:ol.is_jss_line).unlink()

        return result

    def action_draft(self):
        result = super().action_draft()
        for order in self:
            order.order_line.filtered(lambda ol: ol.is_jss_line).unlink()
        return result


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_eligible_jss = fields.Boolean(
        string='Is this a JSS line',
        related='product_id.is_eligible_jss',
        store=True,
        readonly=True  # This makes the field automatically reflect the product's eligibility
    )
    is_jss_line = fields.Boolean(string='Is a JSS Line', default=False)

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)

        res.update(
            {
                'is_jss_line': self.is_jss_line
            }
        )
        return res
