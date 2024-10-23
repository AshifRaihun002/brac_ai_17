from odoo import models, fields, api
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    brac_contribution_jss = fields.Float(string='BRAC Contribution to JSS', compute='_compute_aisp_contribution_jss',
                                         store=True)
    aisp_contribution_jss = fields.Float(
        string='AISP Contribution to JSS',
        compute='_compute_aisp_contribution_jss',
        store=True  # Consider if you need to store this for reporting purposes
    )
    number_of_semen = fields.Integer(string='Number of Semen', compute='_compute_aisp_contribution_jss', store=True)
    amount_of_semen_sales = fields.Integer(string='Amount of Semen Sales', compute='_compute_aisp_contribution_jss',
                                           store=True)
    is_aisp = fields.Boolean(string='Is AISP', related='partner_id.is_aisp')

    @api.depends('order_line.product_id.is_eligible_jss', 'order_line.product_uom_qty')
    def _compute_aisp_contribution_jss(self):
        for order in self:
            if order.partner_id.eligible_for_jss:
                eligible_products_count = sum(
                    line.product_uom_qty for line in order.order_line if line.product_id.is_eligible_jss
                )
                amount_of_eligible_products = sum(
                    line.price_subtotal for line in order.order_line if line.product_id.is_eligible_jss
                )
                aisp_contributed_jss = self.env['ir.config_parameter'].sudo().get_param(
                    'joint_saving_scheme.aisp_contributed_jss')
                brac_contributed_jss = self.env['ir.config_parameter'].sudo().get_param(
                    'joint_saving_scheme.brac_contributed_jss')
                order.number_of_semen = eligible_products_count
                order.amount_of_semen_sales = amount_of_eligible_products
                order.aisp_contribution_jss = eligible_products_count * float(aisp_contributed_jss)
                order.brac_contribution_jss = eligible_products_count * float(brac_contributed_jss)
                order.partner_id.total_jss_amount = order.aisp_contribution_jss + order.brac_contribution_jss

    def action_confirm(self):
        # First, call the super method to ensure the normal confirmation process occurs
        res = super(SaleOrder, self).action_confirm()

        # Search for the JSS_contribution_of_AISP product
        product_id = self.env['ir.config_parameter'].sudo().get_param(
            'joint_saving_scheme.jss_product_id')
        if not product_id:
            # Optionally handle the case where the product does not exist
            # raise ValidationError("please set jss contribution amount for aisp")
            return res
        aisp_contributed_jss = self.env['ir.config_parameter'].sudo().get_param(
            'joint_saving_scheme.aisp_contributed_jss')
        product = self.env['product.product'].sudo().search([('id', '=', int(product_id))])
        # product.list_price = float(brac_contributed_jss)
        # Add a sale order line with this product
        for order in self:
            # Calculate the quantity or any other attributes needed for the new line
            # Assuming the quantity and other attributes are predefined or calculated somehow:
            # quantity = 10  # Placeholder for actual calculation logic
            order.partner_id._compute_eligible_for_jss()
            if order.partner_id.eligible_for_jss:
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

        return res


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
