from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', compute='_compute_asc',
                             help="Area Sales Center(ASC)", readonly=False, store=True, precompute=True)

    # district_id = fields.Many2one('misl.district', string='District', related='asc_id.district_id', store=True)
    region_id = fields.Many2one('misl.region', string='Region', related='asc_id.region_id', store=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='region_id.roadmap_id', store=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', related='region_id.zone_id', store=True)

    week_number = fields.Selection([
        ('week1', 1),
        ('week2', 2),
        ('week3', 3),
        ('week4', 4),
        ('week5', 5)], string='week_number', compute='_calculate_week_number', store=True)
    month_number = fields.Integer(string='Month number', compute='_calculate_week_number', store=True)

    @api.depends('date_order', 'asc_id', 'asc_id.sales_day')
    def _calculate_week_number(self):
        for rec in self:
            if rec.asc_id.id:
                day_dict = {
                    'mon': 0,
                    'tue': 1,
                    'wed': 2,
                    'thu': 3,
                    'fri': 4,
                    'sat': 5,
                    'sun': 6,
                }
                today = fields.datetime.today()
                # first_day = datetime(today.year, today.month, 1)
                first_day = datetime(rec.date_order.year, rec.date_order.month, 1)
                weekday = day_dict.get(rec.asc_id.sales_day)
                first_weekday = first_day + timedelta(days=(weekday - first_day.weekday()) % 7)
                week_number = max(((rec.date_order - first_weekday).days // 7), 0) + 1
                rec.week_number = f'week{week_number}'
                rec.month_number = today.month

    @api.depends('user_id', 'company_id', 'asc_id', 'partner_id')
    def _compute_warehouse_id(self):
        res = super()._compute_warehouse_id()
        for order in self:
            if order.asc_id:
                order.warehouse_id = order.asc_id.warehouse_id
        return res

    def action_confirm(self):
        #TODO 
        for rec in self:
            if not rec.order_line:
                raise UserError(_('No valid product line added'))
            for line in rec.order_line:
                if line.product_uom_qty == 0 and not (line.is_jss_line or line.is_insurance_line):
                    raise UserError(_('Product quantity must be greater than 0'))

        return super().action_confirm()

    def _compute_asc(self):
        user = self.env.user
        # Assuming 'employee_id' field links res.users to hr.employee
        asm_id = user.employee_id.id if user.employee_id else False
        # Fetching ASCs where the current user is the ASM
        user_asc_ids = self.env['misl.area.sales.center'].search(
            ['|', '|', ('asm_id', '=', asm_id), ('zsm_id', '=', asm_id), ('rsm_id', '=', asm_id)])
        self.asc_id = user_asc_ids[0] if user_asc_ids else False
        # for rec in self:
        #     pass

        # for rec in self:
        #     if rec.partner_id.is_aisp:
        #         rec.asc_id = rec.partner_id.asc_id

    @api.onchange('asc_id')
    def _onchange_asc_id(self):
        for rec in self:
            if rec.asc_id:
                rec.warehouse_id = rec.asc_id.warehouse_id


    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        """Inject precomputed datetime boundaries into context for domain filters."""
        res = super(SaleOrder, self).fields_view_get(view_id=view_id, view_type=view_type,
                                                     toolbar=toolbar, submenu=submenu)

        if view_type == 'search':
            # 1) "Today Minus 6 Hours" boundaries:
            #    Start = Yesterday at 18:00
            #    End   = Current Time + 18 hours (adjust to your need)
            today_midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            start_today_minus_6h = (today_midnight - relativedelta(days=1)) + timedelta(hours=18)
            end_today_minus_6h = datetime.now() + timedelta(hours=18)  # Or whatever boundary you need

            # 2) "Last Week" boundaries:
            #    For example: Start = last week's Sunday 18:00, End = last week's Saturday 17:59
            #    (Adjust logic according to your requirements)
            #    Below is an *example* interpretation that tries to match your filter:
            #    'week=-2,days=1, weekday=6, -relativedelta(hour=6)', etc.
            #    You can fine-tune these to match your exact need.
            last_week_start = (today_midnight + relativedelta(weeks=-2, days=1, weekday=6)) - relativedelta(hours=6)
            last_week_end = (today_midnight + relativedelta(weeks=-1, weekday=5)).replace(hour=17, minute=59, second=59)

            # 3) "This Week" boundaries:
            #    Start = this week's Sunday 18:00, End = this week's Saturday 17:59
            #    (Again, adjust to match your actual logic.)
            this_week_start = (today_midnight + relativedelta(weeks=-1, days=1, weekday=6)) - relativedelta(hours=6)
            this_week_end = (today_midnight + relativedelta(weekday=5)).replace(hour=17, minute=59, second=59)

            # Convert all datetimes to string in Odoo format
            def to_odoo_str(dt):
                return dt.strftime('%Y-%m-%d %H:%M:%S')

            if 'context' not in res:
                res['context'] = {}

            res['context'].update({
                # Today Minus 6 Hours
                'start_today_minus_6h': to_odoo_str(start_today_minus_6h),
                'end_today_minus_6h': to_odoo_str(end_today_minus_6h),

                # Last Week
                'last_week_start': to_odoo_str(last_week_start),
                'last_week_end': to_odoo_str(last_week_end),

                # This Week
                'this_week_start': to_odoo_str(this_week_start),
                'this_week_end': to_odoo_str(this_week_end),
            })

        return res
class SaleReportInherit(models.Model):
    _inherit = 'sale.report'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', help="Area Sales Center(ASC)",
                             readonly=True)
    district_id = fields.Many2one('misl.district', string='District')
    region_id = fields.Many2one('misl.region', string='Region')
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap')
    zone_id = fields.Many2one('misl.zone', string='Zone')

    def _select_additional_fields(self):
        res = super()._select_additional_fields()
        res['asc_id'] = "s.asc_id"
        res['region_id'] = "s.region_id"
        res['roadmap_id'] = "s.roadmap_id"
        res['zone_id'] = "s.zone_id"
        return res

    def _group_by_sale(self):
        res = super()._group_by_sale()
        res += """,
            s.asc_id,
            s.roadmap_id,
            s.region_id,
            s.zone_id"""
        return res
