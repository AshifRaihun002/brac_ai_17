from odoo import models, fields, api, _
from datetime import datetime, date, time
import calendar


class AISP(models.Model):
    _inherit = 'res.partner'

    aisp_sales_target_line_ids = fields.One2many('brac.aisp.sales.target.line', 'aisp_id',
                                                 string="AISP Sales Target Lines")
    total_target_value = fields.Float(string="Total Target Value", compute='_compute_total_target_value', store=True)
    total_target_achieved = fields.Float(string="Total Target Achieved", compute='_compute_total_target_achieved',
                                         store=True)
    overall_completion_percentage = fields.Float(string="Overall Completion Percentage",
                                                 compute='_compute_overall_completion_percentage', store=True)

    sale_order_ids = fields.One2many('sale.order', 'partner_id', string="Sales Orders")
    sales_target_id = fields.Many2one('brac.sales.target', string='Sales Target', required=False)

    def _calculate_total_years(self):
        if self.date_of_joining:
            join_date = fields.Date.from_string(self.date_of_joining)
            current_date = fields.Date.today()
            total_years = current_date.year - join_date.year - (
                    (current_date.month, current_date.day) < (join_date.month, join_date.day))
            return total_years
        return 0

    @api.depends('aisp_sales_target_line_ids')
    def _compute_eligible_for_jss_lines(self):
        jss_config = self.env['res.config.settings'].search([], limit=1)
        for record in self:
            total_years = record._calculate_total_years()  # Implement this method to calculate years
            total_sales_quantity = sum(record.aisp_sales_target_line_ids.mapped('target_achieved')) / 12
            if total_years >= jss_config.eligible_years and total_sales_quantity >= jss_config.eligible_sales_quantity:
                if not record.eligible_for_jss:
                    record.jss_start_date = datetime.now()
                record.eligible_for_jss = True
            else:
                record.eligible_for_jss = False

    @api.depends('sale_order_ids')
    def _compute_total_jss_amount(self):
        for record in self:
            total_jss = sum(
                order.brac_contribution_jss + order.aisp_contribution_jss for order in record.sale_order_ids if
                order.state == 'done')
            record.total_jss_amount = total_jss

    @api.depends('aisp_sales_target_line_ids')
    def _compute_total_target_value(self):
        for record in self:
            record.total_target_value = sum(record.aisp_sales_target_line_ids.mapped('target_value'))

    @api.depends('aisp_sales_target_line_ids')
    def _compute_total_target_achieved(self):
        for record in self:
            record.total_target_achieved = sum(record.aisp_sales_target_line_ids.mapped('target_achieved'))

    @api.depends('total_target_value', 'total_target_achieved')
    def _compute_overall_completion_percentage(self):
        for record in self:
            if record.total_target_value:
                record.overall_completion_percentage = (record.total_target_achieved / record.total_target_value) * 100
            else:
                record.overall_completion_percentage = 0.0


class AccountMove(models.Model):
    _inherit = 'account.move'


class AISPSalesTargetLine(models.Model):
    _name = 'brac.aisp.sales.target.line'
    _description = 'AISP Sales Target Line'
    _sql_constraints = [("month_unique_target_id",
                         "UNIQUE(aisp_id, month)",
                         "Duplicated Target for this Month.")
                        ]
    name = fields.Char(string="Description")
    sales_target_id = fields.Many2one('brac.sales.target', string='Sales Target Line', required=True)
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', related='sales_target_id.asc_id')
    aisp_id = fields.Many2one(
        'res.partner',
        string='AISP',
        domain=lambda self: [('asc_id', '=', self.sales_target_id.asc_id.id)],
        required=True,
        ondelete='cascade'
    )
    # product_id = fields.Many2one('product.product', related='sales_target_line_id.product_id', string="Product",
    #                              store=True, readonly=True)
    target_value = fields.Float(string="Assigned Target")
    target_achieved = fields.Float(string="Target Achieved", default=0.0, compute='_compute_completion_percentage')
    # completion_percentage = fields.Float(string="Completion Percentage", compute='_compute_completion_percentage',
    #                                      store=True)
    month = fields.Selection(
        selection=lambda self: self._get_month_selection(),
        string='Month',
        required=True,
        help="Select a month for which the target is set."
    )
    completion_percentage = fields.Float(string="Completion Percentage", compute='_compute_completion_percentage')

    @api.onchange('sales_target_id')
    def _onchange_sales_target_id(self):
        """Dynamically set the domain for the month field based on Sales Target's from_date and to_date."""
        if self.sales_target_id:
            from_date = self.sales_target_id.date_from
            to_date = self.sales_target_id.date_to

            # Calculate the months between from_date and to_date
            months = self._calculate_months_between_dates(from_date, to_date)

            # Set domain for the month field
            return {'domain': {'month': [('id', 'in', months)]}}

    def _calculate_months_between_dates(self, from_date, to_date):
        """Calculate months between two dates and return a list of month values."""
        months = []
        if from_date and to_date:
            start_month = from_date.month
            start_year = from_date.year
            end_month = to_date.month
            end_year = to_date.year

            current_year = start_year
            current_month = start_month

            while current_year < end_year or (current_year == end_year and current_month <= end_month):
                months.append(
                    (str(current_year), calendar.month_name[current_month]))  # Use a string format like "2024-January"
                if current_month == 12:
                    current_month = 1
                    current_year += 1
                else:
                    current_month += 1

        return months

    @api.model
    def _get_month_selection(self):
        """Get selection for month field dynamically."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    @api.depends('target_value', 'month')
    def _compute_completion_percentage(self):
        SaleOrder = self.env['sale.order']
        for record in self:
            start_date_time, end_date_time = self._get_month_date_range(record.sales_target_id.date_from,
                                                                        record.sales_target_id.date_to, record.month)
            product_id_jss = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.jss_product_id')
            insurance_product = self.env['ir.config_parameter'].sudo().get_param(
                'insurance_premium.insurance_product_id')

            total_sales = SaleOrder.search([
                ('partner_id', '=', record.aisp_id.id),
                ('date_order', '>=', start_date_time),
                ('date_order', '<=', end_date_time),
                ('state', '=', 'sale'),  # or 'done' if that's the final state
                ('order_line.product_id', 'not in', (int(product_id_jss), int(insurance_product)))
            ]).mapped('order_line.qty_invoiced')
            total_sales_amount = sum(total_sales)
            # willbe removed afer saleorder properly integrated
            record.target_achieved = total_sales_amount
            record.completion_percentage = (
                                                   total_sales_amount / record.target_value) * 100 if record.target_value else 0
            # record.completion_percentage = (total_sales_amount / record.target_achieved) * 100 if record.target_achieved else 0

    def _get_month_date_range(self, from_date, to_date, selected_month):
        """Calculate the first and last dates for the selected month within the range."""
        # Determine the year and month for the start and end dates
        start_year = from_date.year
        end_year = to_date.year
        # month_index = dict((v.lower(), k) for k, v in enumerate(calendar.month_name) if v)[selected_month.lower()]
        month_index = int(selected_month)
        if month_index == 0:
            return datetime.today(), datetime.today()

        # Set the year based on the start and end date
        if from_date.month > month_index:  # If the from_date is later in the year
            year = end_year
        else:
            year = start_year

        # Get the first and last day of the selected month
        first_day = date(year, month_index, 1)
        last_day = date(year, month_index, calendar.monthrange(year, month_index)[1])

        # Make sure the calculated dates are within the given range
        if first_day < from_date:
            first_day = from_date
        if last_day > to_date:
            last_day = to_date

        first_datetime = datetime.combine(first_day, time.min)  # First moment of the first day
        last_datetime = datetime.combine(last_day, time.max)
        return first_datetime, last_datetime

    # @api.model
    # def create(self, vals):
    #     if 'name' not in vals or not vals['name']:
    #         target_line = self.env['brac.aisp.sales.target.line'].browse(vals.get('sales_target_id'))
    #         aisp = self.env['res.partner'].browse(vals.get('aisp_id'))
    #         vals['name'] = f"{aisp.name} - {target_line.name}"
    #     return super(AISPSalesTargetLine, self).create(vals)
