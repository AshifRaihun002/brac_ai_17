import base64
import io

from odoo import fields, models, api, _

import xlsxwriter
import calendar

MONTH_DICT = {
    "01": "January", "02": "February", "03": "March",
    "04": "April", "05": "May", "06": "June", "07": "July",
    "08": "August", "09": "September", "10": "October", "11": "November", "12": "December"
}


class SaleBudget(models.Model):
    _name = "sale.budget"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Sale Budget"

    name = fields.Char(string="Budget Name", required=True, tracking=True)
    user_id = fields.Many2one('res.users', string="Responsible Person")
    company_id = fields.Many2one('res.company', string="Company")
    fiscal_id = fields.Many2one('account.fiscal.year', string="Fiscal Years")

    date_from = fields.Date('Start Date')
    date_to = fields.Date('End Date')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('validate', 'Validated'),
        ('done', 'Done'),
        ('cancel', 'Cancelled')
    ], 'Status', default='draft', index=True, required=True, readonly=True, copy=False, tracking=True)
    line_ids = fields.One2many(
        comodel_name='sale.budget.line',
        inverse_name='sale_budget_id',
        string='Sales Budget Lines',
        required=False)

    def action_budget_confirm(self):
        self.write({'state': 'confirm'})

    def action_budget_draft(self):
        self.write({'state': 'draft'})

    def action_budget_validate(self):
        self.write({'state': 'validate'})

    def action_budget_cancel(self):
        self.write({'state': 'cancel'})

    def action_budget_done(self):
        self.write({'state': 'done'})

    # ================================================================================
    #                       Compute Budget Sheet\

    def action_compute_budget(self):
        for rec in self:
            for line in rec.line_ids:
                actual_sale = 0
                move_line_ids = self.env['stock.move.line'].search([
                    ('picking_code', '=', 'outgoing'),
                    ('product_id', '=', line.product_id.id),
                    ('state', '=', 'done'),
                    ('date', '>=', line.start_date),
                    ('date', '<=', line.end_date),
                ]).filtered(lambda r: r.lot_id.animal_id.bull_station_id.warehouse_id.id == line.warehouse_id.id)

                # Fetch the sale order lines and related information
                for move_line in move_line_ids:
                    sale_line = move_line.move_id.sale_line_id

                    if sale_line:
                        # Sale order line's price and quantity from stock move line
                        sale_price = sale_line.price_unit
                        move_qty = move_line.quantity  # or move_line.product_uom_qty, depending on your need

                        # Print or process the sale price and move quantity
                        # actual_sale += sale_price * move_qty
                        actual_sale += move_qty
                line.actual = actual_sale

    # ================================================================================

    @api.onchange('fiscal_id')
    def _onchange_fiscal_id(self):
        if self.fiscal_id:
            self.date_from = self.fiscal_id.date_from
            self.date_to = self.fiscal_id.date_to
        else:
            self.date_from = False
            self.date_to = False

    def get_data_for_report(self):
        report_data = {}
        months = []
        month_year_set = set(f"{str(line['month']).zfill(2)}_{line['year']}" for line in self.line_ids)
        sorted_month_year = sorted(month_year_set, key=lambda x: (
            int(x.split('_')[1]), int(x.split('_')[0])))
        for line in self.line_ids:
            mon = f"{str(line['month']).zfill(2)}_{line['year']}"
            warehouse = line.warehouse_id.name
            product = line.product_id.name
            if warehouse not in report_data:
                report_data[warehouse] = {}
            if product not in report_data[warehouse]:
                report_data[warehouse][product] = {}
            if mon not in report_data[warehouse][product]:
                report_data[warehouse][product][mon] = {
                    "budget_unit": 0,
                    "actual_unit": 0,
                    "variance_unit": 0,
                    "percentage_unit": 0,
                    "budget_amount": 0,
                    "actual_amount": 0,
                    "variance_amount": 0,
                    "percentage_amount": 0
                }

            report_data[warehouse][product][mon]["budget_unit"] += line.unit
            report_data[warehouse][product][mon]["actual_unit"] += line.actual
            report_data[warehouse][product][mon]["variance_unit"] += abs(line.actual - line.unit)
            report_data[warehouse][product][mon]["percentage_unit"] += ((
                                                                                    line.actual - line.unit) / line.unit) * 100 if line.budget > 0 else 0
            report_data[warehouse][product][mon]["budget_amount"] += line.budget
            report_data[warehouse][product][mon]["actual_amount"] += line.actual * line.product_id.lst_price
            report_data[warehouse][product][mon]["variance_amount"] += abs(
                line.actual * line.product_id.lst_price - (line.budget))
            report_data[warehouse][product][mon]["percentage_amount"] += ((line.actual * line.product_id.lst_price - (
                line.budget)) / line.budget) * 100 if line.budget > 0 else 0

        return {
            'data': report_data,
            'months': sorted_month_year,
        }

    def get_xlsx_report(self):
        datas = self.get_data_for_report()
        data = datas['data']
        month_data = datas['months']
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()

        bold_format = workbook.add_format({'bold': True})
        center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FFC000', 'align': 'center', 'text_wrap': True, 'border': 1,
             'border_color': 'black'})
        warehouse_format = workbook.add_format(
            {'bold': True, 'bg_color': '#a7f2e6', 'text_wrap': True, 'border': 1,
             'border_color': 'black'})
        grand_total_header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FCD5B4', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'border': 1, 'border_color': 'black'})
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})
        total_format = workbook.add_format(
            {'bold': True, 'bg_color': '#e9b4ed', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'border': 1, 'border_color': 'black'})

        # Adding headers remains the same
        sheet.write(1, 0, 'Particulars', header_format)
        # sheet.write(0,1, '', header_format)
        col = 1

        for month in month_data:
            split_month_year = month.split('_')
            sheet.merge_range(0, col, 0, col + 3, f"{MONTH_DICT.get(split_month_year[0])}-{split_month_year[1]}",
                              grand_total_header_format)
            col += 4

        row = 0
        sheet.merge_range(row, col, row, col + 3, 'Grand Total', grand_total_header_format)
        sheet.write(row + 1, col, 'Budget', header_format)
        sheet.write(row + 1, col + 1, 'Actual', header_format)
        sheet.write(row + 1, col + 2, 'Variance', header_format)
        sheet.write(row + 1, col + 3, '%', header_format)

        col = 1
        for _ in month_data:
            sheet.write(row + 1, col, 'Budget', header_format)
            sheet.write(row + 1, col + 1, 'Actual', header_format)
            sheet.write(row + 1, col + 2, 'Variance', header_format)
            sheet.write(row + 1, col + 3, '%', header_format)

            col += 4

        # Write data rows
        row += 2

        for warehouse, warehouse_data in data.items():
            month_wise_totals = {month: {'budget_unit': 0, 'actual_unit': 0, 'variance_unit': 0, 'percentage_unit': 0,
                                         'budget_amount': 0, 'actual_amount': 0, 'variance_amount': 0,
                                         'percentage_amount': 0}
                                 for month in month_data}
            sheet.merge_range(row, 0, row, 12, warehouse, warehouse_format)
            sheet.write(row + 1, 0, 'Sales in quantity', bold_format)

            row += 2
            for product, months in warehouse_data.items():
                sheet.write(row, 0, product, center_format)

                grand_total_budget_unit = 0
                grand_total_actual_unit = 0
                grand_total_variance_unit = 0
                grand_total_percentage_unit = 0

                col = 1
                for month_num in month_data:
                    # month_num = month.split('_')[0]
                    if month_num in months:
                        budget = months[month_num].get('budget_unit', 0)
                        actual = months[month_num].get('actual_unit', 0)
                        variance = months[month_num].get('variance_unit', 0)
                        percentage = months[month_num].get('percentage_unit', 0)

                        sheet.write(row, col, budget, currency_format)
                        sheet.write(row, col + 1, actual, currency_format)
                        sheet.write(row, col + 2, variance, currency_format)
                        sheet.write(row, col + 3, percentage, currency_format)

                        # Accumulate month-wise totals
                        month_wise_totals[month_num]['budget_unit'] += budget
                        month_wise_totals[month_num]['actual_unit'] += actual
                        month_wise_totals[month_num]['variance_unit'] += abs(actual - budget)
                        month_wise_totals[month_num]['percentage_unit'] += round(((actual - budget) / budget) * 100,
                                                                                 2) if budget > 0 else 0

                        grand_total_budget_unit += budget
                        grand_total_actual_unit += actual
                        grand_total_variance_unit += abs(actual - budget)
                        grand_total_percentage_unit += round(((actual - budget) / budget) * 100, 2) if budget > 0 else 0

                    col += 4

                # Write the row-wise grand total after the months
                sheet.write(row, col, grand_total_budget_unit, bold_format)
                sheet.write(row, col + 1, grand_total_actual_unit, bold_format)
                sheet.write(row, col + 2, grand_total_variance_unit, bold_format)
                sheet.write(row, col + 3, grand_total_percentage_unit, bold_format)

                row += 1
            sheet.write(row, 0, 'Total', total_format)
            col = 1
            for month in month_data:
                total_planned = month_wise_totals[month]['budget_unit']
                total_practical = month_wise_totals[month]['actual_unit']
                total_difference = abs(total_practical - total_planned)
                total_variance = round((total_difference / total_planned) * 100, 2) if total_planned > 0 else 0

                sheet.write(row, col, total_planned, total_format)
                sheet.write(row, col + 1, total_practical, total_format)
                sheet.write(row, col + 2, total_difference, total_format)
                sheet.write(row, col + 3, total_variance, total_format)

                col += 4
            row += 1
            sheet.write(row + 1, 0, 'Sales in Amount', bold_format)
            row += 2
            for product, months in warehouse_data.items():
                sheet.write(row, 0, product, center_format)

                grand_total_budget_amount = 0
                grand_total_actual_amount = 0
                grand_total_variance_amount = 0
                grand_total_percentage_amount = 0

                col = 1
                for month_num in month_data:
                    # month_num = month.split('_')[0]
                    if month_num in months:
                        budget = months[month_num].get('budget_amount', 0)
                        actual = months[month_num].get('actual_amount', 0)
                        variance = months[month_num].get('variance_amount', 0)
                        percentage = months[month_num].get('percentage_amount', 0)

                        sheet.write(row, col, budget, currency_format)
                        sheet.write(row, col + 1, actual, currency_format)
                        sheet.write(row, col + 2, variance, currency_format)
                        sheet.write(row, col + 3, percentage, currency_format)

                        # Accumulate month-wise totals
                        month_wise_totals[month_num]['budget_amount'] += budget
                        month_wise_totals[month_num]['actual_amount'] += actual
                        month_wise_totals[month_num]['variance_amount'] += actual - budget
                        month_wise_totals[month_num]['percentage_amount'] += ((
                                                                                      actual - budget) / budget) * 100 if budget > 0 else 0

                        grand_total_budget_amount += budget
                        grand_total_actual_amount += actual
                        grand_total_variance_amount += abs(actual - budget)
                        grand_total_percentage_amount += round(((actual - budget) / budget) * 100,
                                                               2) if budget > 0 else 0

                    col += 4

                # Write the row-wise grand total after the months
                sheet.write(row, col, grand_total_budget_amount, bold_format)
                sheet.write(row, col + 1, grand_total_actual_amount, bold_format)
                sheet.write(row, col + 2, grand_total_variance_amount, bold_format)
                sheet.write(row, col + 3, grand_total_percentage_amount, bold_format)

                row += 1

            sheet.write(row, 0, 'Total', total_format)
            col = 1
            for month in month_data:
                total_planned = month_wise_totals[month]['budget_amount']
                total_practical = month_wise_totals[month]['actual_amount']
                total_variance = abs(total_planned - total_practical)
                total_percentage = round((total_difference / total_planned) * 100, 2) if total_planned > 0 else 0

                sheet.write(row, col, total_planned, total_format)
                sheet.write(row, col + 1, total_practical, total_format)
                sheet.write(row, col + 2, total_variance, total_format)
                sheet.write(row, col + 3, total_percentage, total_format)

                col += 4
            row += 1

        for down_row in range(0, row):
            sheet.set_row(down_row, 30)

        for each_col in range(1, col):
            sheet.set_column(each_col, each_col, 12)

        workbook.close()
        output.seek(0)

        attachment_id = self.env['ir.attachment'].create({
            'name': "Budget ",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def action_view_sales_budget_lines(self):
        return {
            'name': 'Sales Budget Entries',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree',
            'res_model': 'sale.budget.line',
            'domain': [('sale_budget_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False},
        }
