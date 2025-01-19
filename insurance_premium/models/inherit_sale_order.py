from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, date, timedelta


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # aisp_id = fields.Many2one('res.partner', string='AISP ID')
    aisp_insurance_amount = fields.Float(string='Insurance Amount (AISP)', help='Insurance Amount paid by AISP',
                                        store=True)
    brac_insurance_amount = fields.Float(string='Insurance Amount (BRAC)', help='Insurance Amount paid by BRAC',
                                        store=True)
    is_aisp = fields.Boolean(string='Is AISP', related='partner_id.is_aisp')
    has_edit_insurance = fields.Boolean(string='Has Edit Permission',
                                         default=lambda self: self.env.user.has_group('base.group_erp_manager'),
                                         compute='_compute_has_edit_permission')

    def _compute_has_edit_permission(self):
        for rec in self:
            rec.has_edit_insurance = self.env.user.has_group('base.group_erp_manager')
    def get_fiscal_year_start(self):
        today = fields.Date.today()
        fiscal_last_day = self.company_id.fiscalyear_last_day
        fiscal_last_month = int(self.company_id.fiscalyear_last_month)
        # Determine if today's date is before this year's fiscal year end
        this_year_fiscal_end = date(today.year, fiscal_last_month, fiscal_last_day)
        if today <= this_year_fiscal_end:
            fiscal_year_start = date(today.year - 1, fiscal_last_month, fiscal_last_day) + timedelta(days=1)
        else:
            fiscal_year_start = date(today.year, fiscal_last_month, fiscal_last_day) + timedelta(days=1)
        return fiscal_year_start

    def action_apply_insurance(self):
        self.ensure_one()
        insurance_product = self.env['ir.config_parameter'].sudo().get_param('insurance_premium.insurance_product_id')
        insurance_product_variant = self.env['product.product'].sudo().browse(int(insurance_product))
        # insurance_product_variant = insurance_product_id.product_variant_id
        if not (insurance_product_variant):
            raise ValidationError(_("Please configure an insurance product in the Sales settings."))
        aisp_contributed_insurance = self.env['ir.config_parameter'].sudo().get_param(
            'insurance_premium.aisp_insurance_price')
        brac_contributed_insurance = self.env['ir.config_parameter'].sudo().get_param(
            'insurance_premium.brac_insurance_price')
        # TODO ensure which time duraton or condition willbe used for previous insurance and current insurance

        existing_insurance_line = self.order_line.filtered(lambda l: l.product_id.id == insurance_product_variant.id)
        if existing_insurance_line:
            raise ValidationError(_("Insurance has already been applied to this order."))
        fiscal_year_start = self.get_fiscal_year_start()
        existing_insurance = self.env['sale.order.line'].search([
            ('order_id.partner_id', '=', self.partner_id.id),
            ('product_id', '=', insurance_product_variant.id),
            ('create_date', '>=', fiscal_year_start),
            ('state', 'not in', ['cancel', 'draft'])
        ])
        if existing_insurance:
            raise ValidationError(_("Insurance has already been applied for this fiscal year."))

        insurance_line_vals = {
            'order_id': self.id,
            'product_id': insurance_product_variant.id,
            'name': insurance_product_variant.display_name,
            'product_uom_qty': 1,
            'product_uom': insurance_product_variant.uom_id.id,
            'price_unit': float(aisp_contributed_insurance),
            'is_insurance_line': True,
        }
        self.order_line = [(0, 0, insurance_line_vals)]
        self.aisp_insurance_amount = float(aisp_contributed_insurance)
        self.brac_insurance_amount = float(brac_contributed_insurance)
        self.partner_id._compute_total_insurance_amount()


    def action_confirm(self):
        for rec in self:
            res = super(SaleOrder, rec).action_confirm()
            rec.partner_id._compute_total_insurance_amount()
            return res
    class SaleOrderLine(models.Model):
        _inherit = 'sale.order.line'

        is_insurance_line = fields.Boolean(string='Is a Insurance Line', default=False)

        def _prepare_invoice_line(self, **optional_values):
            res = super()._prepare_invoice_line(**optional_values)

            res.update(
                {
                    'is_insurance_line': self.is_insurance_line
                }
            )
            return res
