import base64
import io

from odoo import fields, models, api, _

import xlsxwriter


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
                        actual_sale += sale_price * move_qty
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
        datas = {}

        for line in self.line_ids:
            warehouse_name = line.warehouse_id.name
            product = line.product_id.name

            # Initialize the list for each warehouse if not already created
            if warehouse_name not in datas:
                datas[warehouse_name] = {}


            if product not in datas[warehouse_name]:
                datas[warehouse_name][product] = []

            # Append the product and related data for the warehouse
            datas[warehouse_name][product].append({
                 # Assuming you want the product name
                "month": line.month,
                "unit": line.unit,
                "budget": line.budget,
                "actual": line.actual,
            })

        return datas

    def get_xlsx_report(self):
        data = self.get_data_for_report()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()
        cell_format = workbook.add_format({'font_size': '12px', 'align': 'center'})
        head = workbook.add_format({'bold': True, 'font_size': '7px'})
        txt = workbook.add_format({'font_size': '10px', 'align': 'center'})
        bold = workbook.add_format({'bold': True})
        sheet.set_column('B:B', 15)
        sheet.set_column('C:C', 20)
        sheet.set_column('D:L', 20)

        sheet.merge_range('A1:B1', 'BRAC Artificial Insemination (AI) Enterprise', head)
        sheet.merge_range('A2:B2', 'For the Year', head)
        sheet.merge_range('A3:B3', 'Sales  in quantity', head)

        row = 5
        col = 1




        totals = {
            'total_gross': 0.0,
            'total_insurable_earnings': 0.0,
            'net_pay': 0.0,
            'fed_tax': 0.0,
            'prov_tax': 0.0,
            'cpp': 0.0,
            'cpp2': 0.0,
            'ei': 0.0,
            'employer_ei': 0.0
        }

        for warehouse, warehouse_data in data.items():
            row += 1
            # Write pay cycle and pay period header
            sheet.write(row , col, warehouse)


            for product,product_data in warehouse_data.items():

                row += 1
                sheet.write(row+1, col , product)
                for rec in product_data:
                    sheet.write(row+1, col + 1, rec['budget'])
                    sheet.write(row+1, col + 2, rec['actual'])
                col += 1




                # # Update totals
                # totals['total_gross'] += payslip['total_gross']
                # totals['total_insurable_earnings'] += payslip['total_insurable_earnings']
                # totals['net_pay'] += payslip['net_pay']
                # totals['fed_tax'] += payslip['fed_tax']
                # totals['prov_tax'] += payslip['prov_tax']
                # totals['cpp'] += payslip['cpp']
                # totals['cpp2'] += payslip['cpp2']
                # totals['ei'] += payslip['ei']
                # totals['employer_ei'] += payslip['employer_ei']

        # row += 1  # Leave a blank row between different pay cycles
        # sheet.write(row, col, 'Total', bold)  # Total label
        #
        # # Write totals for the current pay cycle
        # sheet.write(row, col + 3, totals['total_gross'])
        # sheet.write(row, col + 4, totals['total_insurable_earnings'])
        # sheet.write(row, col + 5, totals['net_pay'])
        # sheet.write(row, col + 6, totals['fed_tax'])
        # sheet.write(row, col + 7, totals['prov_tax'])
        # sheet.write(row, col + 8, totals['cpp'])
        # sheet.write(row, col + 9, totals['cpp2'])
        # sheet.write(row, col + 10, totals['ei'])
        # sheet.write(row, col + 11, totals['employer_ei'])

        row += 1  # Move to the next row for the next pay cycle

        workbook.close()
        output.seek(0)

        attachment_id = self.env['ir.attachment'].create({
            'name': f"Budget - {_('XLSX report')}",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }
