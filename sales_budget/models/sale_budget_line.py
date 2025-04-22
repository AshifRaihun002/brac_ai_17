from datetime import datetime, timedelta
import calendar

MONTH_SELECTION = [
    ('01', 'January'), ('02', 'February'), ('03', 'March'), ('04', 'April'),
    ('05', 'May'), ('06', 'June'), ('07', 'July'), ('08', 'August'),
    ('09', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
]

from odoo import fields, models, api


class SaleBudget(models.Model):
    _name = "sale.budget.line"
    _description = "Sale Budget line"

    sale_budget_id = fields.Many2one('sale.budget', string='Sale Budget')
    product_id = fields.Many2one("product.product", string="Product", required=True)
    month = fields.Selection(MONTH_SELECTION, string="Month", required=True)
    year = fields.Integer(string="Year", default=lambda self: datetime.now().year)
    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    unit = fields.Float(string="Unit")
    budget = fields.Float(string="Budget",compute='_compute_budget', store=True)
    actual = fields.Float(string="Actual")
    warehouse_id = fields.Many2one("stock.warehouse", string="Warehouse", required=True)

    @api.depends('product_id', 'unit')
    def _compute_budget(self):
        for rec in self:
            rec.budget = rec.unit*rec.product_id.lst_price
    @api.onchange('month', 'year')
    def _onchange_month(self):
        if self.month and self.year:
            month_int = int(self.month)
            _, last_day = calendar.monthrange(self.year, month_int)
            self.start_date = datetime(self.year, month_int, 1).date()
            self.end_date = datetime(self.year, month_int, last_day).date()
        else:
            self.start_date = False
            self.end_date = False
