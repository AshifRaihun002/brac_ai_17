# -*- coding: utf-8 -*-


from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SalesTargetLine(models.Model):
    _name = 'brac.sales.target.line'
    _description = 'Sales Target Line'

    name = fields.Char(string="Description")
    product_id = fields.Many2one('product.product', string="Product", required=True)
    target_jan = fields.Float(string="January")
    target_feb = fields.Float(string="February")
    target_mar = fields.Float(string="March")
    target_apr = fields.Float(string="April")
    target_may = fields.Float(string="May")
    target_jun = fields.Float(string="June")
    target_jul = fields.Float(string="July")
    target_aug = fields.Float(string="August")
    target_sep = fields.Float(string="September")
    target_oct = fields.Float(string="October")
    target_nov = fields.Float(string="November")
    target_dec = fields.Float(string="December")
    target_id = fields.Many2one('brac.sales.target', string="Sales Target", ondelete='cascade')
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)


    @api.depends('target_jan', 'target_feb', 'target_mar', 'target_apr', 'target_may', 'target_jun', 'target_jul',
                 'target_aug', 'target_sep', 'target_oct', 'target_nov', 'target_dec')
    def _compute_yearly_target(self):
        for line in self:
            line.yearly_target = sum([
                line.target_jan, line.target_feb, line.target_mar, line.target_apr, line.target_may,
                line.target_jun, line.target_jul, line.target_aug, line.target_sep, line.target_oct,
                line.target_nov, line.target_dec
            ])

    yearly_target = fields.Float(string="Yearly Target", compute="_compute_yearly_target", store=True)


class SalesTarget(models.Model):
    _name = 'brac.sales.target'
    _description = 'Sales Target'

    name = fields.Char(string="Name", required=True, copy=False, readonly=True, index=True, default='New')

    asc_id = fields.Many2one('misl.area.sales.center', string="ASC", required=True)
    zone_id = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id', store=True)
    asm_id = fields.Many2one('hr.employee', related='asc_id.asm_id', string='ASM',
                             store=True)
    zsm_id = fields.Many2one('hr.employee', related='asc_id.zsm_id', string='ZSM', )
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True)
    rsm_id = fields.Many2one('hr.employee', related='asc_id.rsm_id', string='RSM', store=True)
    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    date_from = fields.Date(string="From Date", related='fiscal_year.date_from', required=True)
    date_to = fields.Date(string="To Date", related='fiscal_year.date_to', required=True)
    yearly_sales_target_quantity = fields.Float(string="Yearly Sales Target Quantity",
                                                compute='_compute_yearly_sales_target_quantity', store=True)
    weekly_target_quantity = fields.Float(string="Weekly Target Quantity", compute='_compute_weekly_target_quantity',
                                          store=True)

    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'sales_target')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'sales_target')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the culling process is fully approved.")
    target_achieved_percentage = fields.Float(string="Target Achieved Percentage",
                                              compute='_compute_target_achieved_percentage', store=True)
    aisp_sales_target_line_ids = fields.One2many('brac.aisp.sales.target.line', 'sales_target_id',
                                                 string="AISP Sales Target Lines")
    target_line_ids = fields.One2many('brac.sales.target.line', 'target_id', string="Sales Target Lines")
    approval_history_line_ids = fields.One2many('target.approval.history', 'target_id', string="Approval History")
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)


    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.target.sequence') or 'New'
        return super(SalesTarget, self).create(vals)

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'sales_target'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage and self.env.user in next_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in next_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })
        # if next_stage.is_final():
        #     self.approval_stage_id = next_stage.id
        #     self.is_approved = True
        #     self.state = 'approved'
        # elif next_stage and self.env.user in next_stage.user_ids:
        #     self._log_approval_history(current_stage, next_stage)
        #     self.approval_stage_id = next_stage.id
        #     self.state = 'approval_pending'
        # elif next_stage and not self.env.user in next_stage.user_ids:
        #     raise UserError("You are not allowed to approve this stage.")

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.send.back.wizard',
            'view_id': self.env.ref('sales_target.send_back_wizard_form').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        # self._register_send_back()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'sales_target'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in previous_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['target.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'target_id': self.id,
            'notes': notes
        })

    @api.depends('target_line_ids.yearly_target')
    def _compute_yearly_sales_target_quantity(self):
        for record in self:
            record.yearly_sales_target_quantity = sum(record.target_line_ids.mapped('yearly_target'))

    @api.depends('yearly_sales_target_quantity')
    def _compute_weekly_target_quantity(self):
        for record in self:
            record.weekly_target_quantity = int(record.yearly_sales_target_quantity / 52)

    @api.depends('yearly_sales_target_quantity')
    def _compute_target_achieved_percentage(self):
        SaleOrder = self.env['sale.order'].sudo()
        for record in self:
            total_sales = SaleOrder.search([
                ('asc_id', '=', record.asc_id.id),
                ('date_order', '>=', record.date_from),
                ('date_order', '<=', record.date_to),
                ('state', '=', 'sale')
            ]).mapped('order_line.qty_invoiced')
            total_sales_amount = sum(total_sales)
            record.target_achieved_percentage = (total_sales_amount / record.yearly_sales_target_quantity) * 100 if record.yearly_sales_target_quantity else 0

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.target.sequence') or 'New'
        return super(SalesTarget, self).create(vals)

    def get_report_data(self):
        """Fetch data for the report."""
        report_data = []
        for line in self.aisp_sales_target_line_ids:
            report_data.append({
                'asc_name': line.asc_id.name,
                'region_name': line.asc_id.region_id.name if line.asc_id.region_id else '',
                'aisp_name': line.aisp_id.name,
                'aisp_id': line.aisp_id.id,
                'jan_target': line.target_value_jan,  # Replace with your field names
                'jan_achieve': line.achieved_value_jan,  # Replace with your field names
                'feb_target': line.target_value_feb,  # Replace with your field names
                'feb_achieve': line.achieved_value_feb,  # Replace with your field names
                'mar_target': line.target_value_mar,  # Replace with your field names
                'mar_achieve': line.achieved_value_mar,  # Replace with your field names
                'total_target': line.total_target,  # Replace with your field names
                'total_achieve': line.total_achieve,  # Replace with your field names
                'remarks': line.remarks  # Replace with your field names
            })
        return report_data
