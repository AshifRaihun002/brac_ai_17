# -*- coding: utf-8 -*-


from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import calendar
from datetime import datetime, date, time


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
    _sql_constraints = [
        ('unique_target', 'UNIQUE(fiscal_year, asc_id)',
         'An asc can exists only in a specific fiscal year.')
    ]
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    name = fields.Char(string="Name", required=True, copy=False, readonly=True, index=True, default='New')

    asc_id = fields.Many2one('misl.area.sales.center', string="ASC", required=True)
    asc_code = fields.Char(string="ASC Code", related='asc_id.code', store=True)
    zone_id = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id', store=True)
    asm_id = fields.Many2one('hr.employee', related='asc_id.asm_id', string='ASM',
                             store=True)
    zsm_id = fields.Many2one('hr.employee', related='asc_id.zsm_id', string='ZSM', )
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True)
    rsm_id = fields.Many2one('hr.employee', related='asc_id.rsm_id', string='RSM', store=True)
    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    date_from = fields.Date(string="From Date", related='fiscal_year.date_from', required=True)
    date_to = fields.Date(string="To Date", related='fiscal_year.date_to', required=True)
    # month = fields.Selection(
    #     selection=lambda self: self._get_month_selection(),
    #     string='Month',
    #     required=True,
    #     default=lambda self: self._get_month_selection()[0][0],
    #     help="Select a month for which the target is set."
    # )
    yearly_sales_target_quantity = fields.Float(string="Yearly Sales Target Quantity (Dosage)",
                                                compute='_compute_yearly_sales_target_quantity')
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
                                 help="Indicates if the Sales target is fully approved.")
    target_achieved_percentage = fields.Float(string="Yearly target Percentage",
                                              compute='_compute_target_achieved_percentage', store=False)
    yearly_target_achieved_quantity = fields.Float(string="Yearly Target Achieved Quantity",
                                                   compute='_compute_target_achieved_percentage', store=False)
    aisp_sales_target_line_ids = fields.One2many('brac.aisp.sales.target.line', 'sales_target_id',
                                                 string="AISP Sales Target Lines")
    # target_line_ids = fields.One2many('brac.sales.target.line', 'target_id', string="Sales Target Lines")
    product_sales_target_line_ids = fields.One2many('brac.product.sales.target.line', 'sales_target_id',
                                                    string="Sales product Target Lines")
    approval_history_line_ids = fields.One2many('target.approval.history', 'target_id', string="Approval History")
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)

    # def _get_month_selection(self):
    #     return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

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
        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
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
        if previous_stage and self.env.user in current_stage.user_ids:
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

    @api.depends('product_sales_target_line_ids.target_value')
    def _compute_yearly_sales_target_quantity(self):
        for record in self:
            record.yearly_sales_target_quantity = round(sum(record.product_sales_target_line_ids.mapped('target_value')))

    @api.depends('yearly_sales_target_quantity')
    def _compute_weekly_target_quantity(self):
        for record in self:
            record.weekly_target_quantity = int(record.yearly_sales_target_quantity / 52)

    # @api.depends('yearly_sales_target_quantity', 'product_sales_target_line_ids.target_achieved',
    #              'product_sales_target_line_ids.target_value')
    def _compute_target_achieved_percentage(self):
        for record in self:
            if not record.product_sales_target_line_ids:
                record.target_achieved_percentage = 0
            target_total, target_achieved = 0, 0
            for line in record.product_sales_target_line_ids:
                line._compute_completion_percentage()
                if line.target_value:
                    target_total += line.target_value
                    target_achieved += line.target_achieved

            record.target_achieved_percentage = (target_achieved / target_total) * 100 if target_total else 0
            record.yearly_target_achieved_quantity = target_achieved

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.target.sequence') or 'New'
        return super(SalesTarget, self).create(vals)

    # def get_report_data(self):
    #     """Fetch data for the report."""
    #     report_data = []
    #     for line in self.aisp_sales_target_line_ids:
    #         report_data.append({
    #             'asc_name': line.asc_id.name,
    #             'region_name': line.asc_id.region_id.name if line.asc_id.region_id else '',
    #             'aisp_name': line.aisp_id.name,
    #             'aisp_id': line.aisp_id.id,
    #             'jan_target': line.target_value_jan,  # Replace with your field names
    #             'jan_achieve': line.achieved_value_jan,  # Replace with your field names
    #             'feb_target': line.target_value_feb,  # Replace with your field names
    #             'feb_achieve': line.achieved_value_feb,  # Replace with your field names
    #             'mar_target': line.target_value_mar,  # Replace with your field names
    #             'mar_achieve': line.achieved_value_mar,  # Replace with your field names
    #             'total_target': line.total_target,  # Replace with your field names
    #             'total_achieve': line.total_achieve,  # Replace with your field names
    #             'remarks': line.remarks  # Replace with your field names
    #         })
    #     return report_data


class WeeklyTarget(models.Model):
    _name = 'brac.weekly.target'
    _description = 'Weekly Target'

    name = fields.Char(string="Name")
    target = fields.Float(string="Weekly Target")
    achieve = fields.Float(string="Weekly Achieved")
    completion_percentage = fields.Float(string="Completion Percentage")
    target_line_id = fields.Many2one('brac.product.sales.target.line', string='Sales Target', ondelete='cascade')


class ProductSalesTargetLine(models.Model):
    _name = 'brac.product.sales.target.line'
    _description = 'Product Sales Target Line'
    _sql_constraints = [
        ('unique_product_per_target', 'UNIQUE(sales_target_id, product_id, month)',
         'A product can only have one target per month in a specific sales target.')
    ]
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']

    name = fields.Char(string="Name", required=True, copy=False, readonly=True, index=True, default='New')
    sales_target_id = fields.Many2one('brac.sales.target', string='Sales Target', required=True)
    product_id = fields.Many2one('product.template', string='Product', required=True, ondelete='cascade')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)',
                             related='sales_target_id.asc_id', store=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', related='sales_target_id.zone_id', store=True)
    region_id = fields.Many2one('misl.region', string='Region', related='sales_target_id.region_id', store=True)
    target_value = fields.Float(string="Target (Dozes)", default=0.0)
    target_achieved = fields.Float(string="Sales", store=True)
    month = fields.Selection(
        selection=lambda self: self._get_month_selection(),
        string='Month',
        default=lambda self: self._get_month_selection()[0][0],
        help="Select a month for which the target is set.",
        required=True,
        store=True,
    )
    weekly_target_quantity = fields.Integer(string="Weekly Target", default=0,
                                            compute='_calculate_weekly_target_quantity')
    weekly_target_lines = fields.One2many('brac.weekly.target', 'target_line_id', string="Weekly Target")
    completion_percentage = fields.Float(string="Achievement (%)", store=True)

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('product.sales.target.sequence') or 'New'
        return super(ProductSalesTargetLine, self).create(vals)

    @api.onchange('sales_target_id')
    def _onchange_sales_target_id(self):
        if self.sales_target_id:
            from_date = self.sales_target_id.date_from
            to_date = self.sales_target_id.date_to
            months = self._calculate_months_between_dates(from_date, to_date)
            return {'domain': {'month': [('id', 'in', months)]}}

    def _calculate_months_between_dates(self, from_date, to_date):
        months = []
        if from_date and to_date:
            start_month = from_date.month
            start_year = from_date.year
            end_month = to_date.month
            end_year = to_date.year

            current_year = start_year
            current_month = start_month
            while current_year < end_year or (current_year == end_year and current_month <= end_month):
                months.append((str(current_year), calendar.month_name[current_month]))
                if current_month == 12:
                    current_month = 1
                    current_year += 1
                else:
                    current_month += 1
        return months

    @api.model
    def _get_month_selection(self):
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    @api.onchange('product_id', 'target_value', 'month')
    def _compute_completion_percentage(self):
        SaleOrder = self.env['sale.order']
        for record in self:
            start_date, end_date = self._get_month_date_range(record.sales_target_id.date_from,
                                                              record.sales_target_id.date_to, record.month)
            total_sales_lines = SaleOrder.search([
                ('asc_id', '=', record.sales_target_id.asc_id.id),
                ('date_order', '>=', start_date),
                ('date_order', '<=', end_date),
                ('state', '=', 'sale')
            ])

            total_sales_amount = 0.0
            for order in total_sales_lines:
                for line in order.order_line:
                    if line.product_id.product_tmpl_id.id == record.product_id.id:
                        total_sales_amount += line.qty_invoiced if line.qty_invoiced else 0

            # total_sales_amount = sum(total_sales)

            record.target_achieved = total_sales_amount
            record.completion_percentage = (
                                                   total_sales_amount / record.target_value) * 100 if record.target_value else 0.0

    @api.model
    def unlink(self):
        res = super().unlink()
        if self.ids:
            self.env['brac.weekly.target'].sudo().search([('target_line_id', '=', self.ids[0])]).unlink()
        return res

    def _get_month_date_range(self, from_date, to_date, selected_month):
        month_index = int(selected_month)
        if month_index == 0:
            return datetime.today(), datetime.today()
        if not from_date or not to_date:
            return datetime.today(), datetime.today()
        year = from_date.year if from_date.month <= month_index else to_date.year
        first_day = date(year, month_index, 1)
        last_day = date(year, month_index, calendar.monthrange(year, month_index)[1])
        if first_day < from_date:
            first_day = from_date
        if last_day > to_date:
            last_day = to_date
        return first_day, last_day

    @api.depends('target_value', 'target_achieved', 'month', 'asc_id')
    def _calculate_weekly_target_quantity(self):
        for rec in self:
            date_list = rec.find_days_in_month(rec.sales_target_id.date_from, rec.sales_target_id.date_to,
                                               rec.sales_target_id.asc_id.sales_day, int(rec.month))
            assigned_target = rec.target_value / (len(date_list) - 1)
            rec.weekly_target_quantity = assigned_target

    @api.onchange('target_value', 'target_achieved', 'month')
    def _calculate_weekly_target(self):
        for rec in self:
            date_list = rec.find_days_in_month(rec.sales_target_id.date_from, rec.sales_target_id.date_to,
                                               rec.sales_target_id.asc_id.sales_day, int(rec.month))
            SaleOrder = rec.env['sale.order']

            assigned_target = rec.target_value / (len(date_list) - 1)
            if rec.ids:
                rec.env['brac.weekly.target'].sudo().search([('target_line_id', '=', rec.ids[0])]).unlink()
                for i in range(1, len(date_list)):
                    date_from = date_list[i - 1]
                    date_to = date_list[i]
                    total_sales_lines = SaleOrder.search([
                        ('asc_id', '=', rec.sales_target_id.asc_id.id),
                        ('date_order', '>=', date_from),
                        ('date_order', '<=', date_to),
                        ('state', '=', 'sale')
                    ])
                    total_sales_amount = 0.0
                    for order in total_sales_lines:
                        for line in order.order_line:
                            if line.product_id.id == rec.product_id.id:
                                total_sales_amount += line.qty_invoiced if line.qty_invoiced else 0
                    rec.env['brac.weekly.target'].sudo().create({
                        'target_line_id': rec.ids[0],
                        'target': assigned_target,
                        'name': f"week{i}",
                        'achieve': total_sales_amount,
                        'completion_percentage': (
                                                         total_sales_amount / assigned_target) * 100 if assigned_target else 0.0
                    })

    def find_days_in_month(self, start_date, end_date, day, month):
        if not start_date or not end_date or not day or not month:
            return []
        if day not in ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']:
            raise ValidationError(
                "Invalid day of week must be in the format 'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'")
        month_dict = {
            'mon': 0,
            'tue': 1,
            'wed': 2,
            'thu': 3,
            'fri': 4,
            'sat': 5,
            'sun': 6,
        }
        day_of_week = month_dict.get(day, None)
        if day_of_week == None:
            raise ValidationError(
                "Invalid day of week must be in the format 'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'")
        # start_date = datetime.strptime(start_date_str, "%m/%d/%Y")
        # end_date = datetime.strptime(end_date_str, "%m/%d/%Y")
        days_in_month = []

        current_date = start_date
        while current_date <= end_date:
            if current_date.month == month:
                for day in range(1, 32):
                    try:
                        date = datetime(current_date.year, month, day, 0, 0, 0)
                        # last_day_of_month = calendar.monthrange(current_date.year, current_date.month)[1]
                        # if day == last_day_of_month:
                        #     max_time_date = datetime(current_date.year, month, day, 23, 59, 59)
                        #     days_in_month.append(max_time_date)
                        if day == 1:
                            days_in_month.append(date)
                        if date.weekday() == day_of_week:
                            max_time_date = datetime(date.year, month, day, 23, 59, 59)
                            days_in_month.append(max_time_date)
                    except ValueError:
                        continue
            if current_date.month == 12:
                current_date_time = datetime(current_date.year + 1, 1, 1)
                current_date = current_date_time.date()
            else:
                current_date_time = datetime(current_date.year, current_date.month + 1, 1)
                current_date = current_date_time.date()
        return days_in_month
