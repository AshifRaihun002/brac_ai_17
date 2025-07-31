from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    payment_status = fields.Selection(
        [('not_paid', 'Not Paid'), ('partial_paid', 'Partial Paid'), ('fully_paid', 'Full Paid'),
         ('nothing', 'Invoice Not Created')], string="Payment Status", compute="_compute_payment_status",
        copy=False, store=True, readonly=True, default="not_paid")

    has_date_edit_permission = fields.Boolean(string='Has Date Edit Permission',
                                              default=lambda self: self.env.user.has_group('base.group_erp_manager'),
                                              compute='_compute_has_date_edit_permission')
    can_show_delivery_button = fields.Boolean(string='Can Show Delivery Button',
                                              compute='_compute_can_show_delivery_button', default=False)

    brac_payment_method = fields.Selection(
        [('none', 'None'),
         ('ho', 'HO'),
         ('bkash', 'Bkash'),
         ('advance', 'Advance'),
         ('multi', 'Multi')
         ],
        string="BRAC Payment Method",
        default='none',
        compute='_compute_brac_payment_method',
        copy=False,
        store=True,
    )

    brac_payment_ids = fields.Many2many('account.payment', string="BRAC Payments", readonly=True)
    brac_payment_journal_ids = fields.Many2many('account.journal', string="BRAC Payment Methods", readonly=True)

    is_bullstation_sale = fields.Boolean(string='Is Bullstation Sale', default=False)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    @api.depends('is_bullstation_sale', 'bull_station_id')
    def _compute_warehouse_id(self):
        res = super()._compute_warehouse_id()
        for order in self:
            if order.is_bullstation_sale and order.bull_station_id:
                order.warehouse_id = order.bull_station_id.warehouse_id
        return res
    @api.depends('invoice_ids.payment_state', 'invoice_ids.amount_residual', 'invoice_ids.state')
    def _compute_brac_payment_method(self):
        for rec in self:
            if rec.invoice_ids:
                invoices = rec.invoice_ids.filtered(lambda x: x.state == 'posted')
                all_payments = []
                all_payment_ids = []
                for invoice in invoices:

                    if invoice.invoice_payments_widget:
                        invoice_payment_widget = invoice.invoice_payments_widget.get('content')
                        if invoice_payment_widget:
                            invoice_payments = [x.get('journal_name') for x in invoice_payment_widget]
                            invoice_payment_ids = [x.get('account_payment_id') for x in invoice_payment_widget]
                            all_payments.extend(invoice_payments)
                            all_payment_ids.extend(invoice_payment_ids)
                payment_ids = self.env['account.payment'].sudo().search([('id', 'in', all_payment_ids)])
                rec.brac_payment_ids = payment_ids
                rec.brac_payment_journal_ids = payment_ids.journal_id
                unique_payments = list(set(all_payments))
                if len(unique_payments) == 0:
                    rec.brac_payment_method = 'none'
                elif len(unique_payments) > 1:
                    rec.brac_payment_method = 'multi'
                else:
                    if unique_payments[0] == 'Current Accounts with Ho':
                        rec.brac_payment_method = 'ho'
                    elif unique_payments[0] == 'Bkash':
                        rec.brac_payment_method = 'bkash'
                    else:
                        rec.brac_payment_method = 'advance'

    @api.depends('payment_type', 'payment_status', 'delivery_count')
    def _compute_can_show_delivery_button(self):
        for rec in self:
            rec.can_show_delivery_button = False
            if rec.env.user.has_group('base.group_erp_manager'):
                rec.can_show_delivery_button = True
            else:
                if rec.payment_status == 'fully_paid':
                    rec.can_show_delivery_button = True
                else:
                    if rec.payment_type == 'credit' and rec.delivery_count > 0 and rec.invoice_ids:
                        rec.can_show_delivery_button = True

    def _compute_has_date_edit_permission(self):
        for rec in self:
            if rec.env.user.has_group('base.group_erp_manager'):
                rec.has_date_edit_permission = True
            else:
                rec.has_date_edit_permission = False

    @api.depends('invoice_ids.payment_state', 'invoice_ids.amount_residual', 'invoice_ids.state')
    def _compute_payment_status(self):
        for rec in self:
            if rec.invoice_ids:
                invoices = rec.invoice_ids.filtered(lambda x: x.state == 'posted')
                full_paid = 0
                partial_paid = 0
                no_paid = 0
                for lines in invoices:
                    if lines.amount_residual == 0.0:
                        full_paid += 1
                    elif lines.amount_residual < lines.amount_total and lines.amount_residual > 0:
                        partial_paid += 1
                    else:
                        no_paid += 1
                if full_paid > 0 and partial_paid == 0 and no_paid == 0:
                    rec.payment_status = 'fully_paid'
                elif full_paid > 0 or full_paid == 0 and partial_paid > 0:
                    rec.payment_status = 'partial_paid'
                else:
                    rec.payment_status = 'not_paid'
            else:
                rec.payment_status = 'nothing'
