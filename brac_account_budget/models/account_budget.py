# -*- coding: utf-8 -*-
import base64
import io
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import xlsxwriter
from datetime import datetime, timedelta
import calendar
from copy import deepcopy

MONTH_DICT = {
    "01": "January", "02": "February", "03": "March",
    "04": "April", "05": "May", "06": "June", "07": "July",
    "08": "August", "09": "September", "10": "October", "11": "November", "12": "December"
}


class BracAccountBudgetHead(models.Model):
    _name = 'crossovered.budget.account.head'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Budget Account Head'

    name = fields.Char(string='Name')
    code = fields.Char(string='Code')

    # acc_head_names = [
    #     ('revenue', 'Revenue'),
    #     ('direct_cost', 'Direct Cost'),
    #     ('cogs', 'CoGS'),
    #     ('sade', 'Selling & Administrative Expenses'),
    #     ('interest_income__ci', 'Interest Income / (Expense) on Capital Investment'),
    #     ('itp', 'Income Tax Provision '),
    #     ('others', 'Others'),
    # ]
    #
    # account_head_name = fields.Selection(acc_head_names, default='revenue', string="Account Head-Name", store=True)
    cross_budget_id = fields.Many2one(
        'crossovered.budget',
        string='Corss Over Budget'
    )
    budget_type = fields.Selection(related='cross_budget_id.budget_type', store=True)


class BracAccountBudget(models.Model):
    _inherit = 'crossovered.budget'

    BUDGET_TYPES = [
        ('budget_profitloss', 'Profit Loss'),
        ('budget_capex', 'CAPEX Budget'),
        ('budget_opex', 'Opex Budget'),
    ]

    budget_type = fields.Selection(BUDGET_TYPES, default='budget_profitloss', string="Budget Type", required=False)

    def _head_wise_budget_format(
            self, worksheet, start_row, month_data, head_name, total_head_item, bold_format,
            center_format, currency_format, head_type=""
    ):
        """
            params:

            return :
                end_row: This the end row
                month wise total

        """
        row = start_row
        worksheet.merge_range(row, 0, row, 6, head_name, bold_format)
        row += 1
        # col_total_revenue_planned = 0
        # col_total_revenue_practical = 0
        # col_total_revenue_difference = 0
        # col_total_revenue_var_per_percent = 0

        # This for Revenue(Head) total month wise
        rev_month_wise_totals = {
            month: {'planned': 0, 'planned_post_percent': 0, 'practical': 0, 'difference': 0, 'var_percent': 0} for
            month
            in
            month_data}

        for coa, months in total_head_item.items():
            worksheet.write(row, 0, coa, center_format)

            row_total_revenue_planned = 0
            row_total_revenue_planned_post_percent = 0

            row_total_revenue_practical = 0
            row_total_revenue_difference = 0
            row_total_revenue_var_per_percent = 0

            col = 1
            for month_index, month in enumerate(month_data):
                month_num = month.split('_')[0]
                if month_num in months:
                    planned_amount = abs(months[month_num].get('planned_amount', 0)) if head_type == 'positive' else \
                        months[month_num].get('planned_amount', 0)
                    budget_post_percent = (
                            planned_amount / rev_month_wise_totals.get(month, {}).get('planned', 0) * 100) if (
                            rev_month_wise_totals.get(month, {}).get('planned',
                                                                     0) > 0 and head_name != 'Revenue') else 0

                    practical_amount = abs(months[month_num].get('practical_amount', 0)) if head_type == 'positive' else \
                        months[month_num].get('practical_amount', 0)
                    actual_post_percent = (
                            practical_amount / rev_month_wise_totals.get(month, {}).get('practical', 0) * 100) if (
                            rev_month_wise_totals.get(month, {}).get('planned',
                                                                     0) > 0 and head_name != 'Revenue') else 0
                    percentage = abs(months[month_num].get('percentage', 0)) if head_type == 'positive' else months[
                        month_num].get('percentage', 0)

                    difference = practical_amount - planned_amount
                    var_percent = (difference / planned_amount) * 100 if planned_amount > 0 else 0

                    worksheet.write(row, col, planned_amount, currency_format)
                    worksheet.write(row, col + 1, f'{budget_post_percent} %', currency_format)

                    worksheet.write(row, col + 2, practical_amount, currency_format)
                    worksheet.write(row, col + 3, percentage, currency_format)
                    # worksheet.write(row, col + 3, actual_post_percent, currency_format)
                    worksheet.write(row, col + 4, difference, currency_format)
                    worksheet.write(row, col + 5, var_percent, currency_format)

                    # columns wise each-month sum(): to the right
                    row_total_revenue_planned += planned_amount
                    row_total_revenue_planned_post_percent += budget_post_percent

                    row_total_revenue_practical += practical_amount
                    row_total_revenue_difference += difference
                    row_total_revenue_var_per_percent += percentage

                    # Row-wise Budget Total(Month wise to down)
                    # Very Important Use
                    rev_month_wise_totals[month]['planned'] += planned_amount
                    rev_month_wise_totals[month]['planned_post_percent'] += budget_post_percent

                    rev_month_wise_totals[month]['practical'] += practical_amount
                    rev_month_wise_totals[month]['difference'] += difference
                    rev_month_wise_totals[month]['var_percent'] += var_percent

                col += 6

            # Write the row-wise grand total after the months
            worksheet.write(row, col, row_total_revenue_planned, bold_format)
            worksheet.write(row, col + 1, row_total_revenue_planned_post_percent, bold_format)

            worksheet.write(row, col + 2, row_total_revenue_practical, bold_format)
            worksheet.write(row, col + 4, row_total_revenue_difference, bold_format)
            worksheet.write(row, col + 5, row_total_revenue_var_per_percent, bold_format)

            row += 1

        worksheet.write(row, 0, f'{head_name} Total', bold_format)

        col = 1
        row_total_grand_revenue_planned = 0
        row_total_grand_revenue_planned_post_percent = 0
        row_total_grand_revenue_practical = 0
        row_total_grand_revenue_difference = 0
        row_total_grand_revenue_var_per_percent = 0

        # (Ex: A.Total) head wise: rows sum after rows data ends
        for month in month_data:
            total_planned = rev_month_wise_totals[month]['planned']
            total_planned_post_percent = rev_month_wise_totals[month]['planned_post_percent']

            total_practical = rev_month_wise_totals.get(month, {}).get('practical', 0)
            total_difference = total_practical - total_planned
            total_variance = round((total_difference / total_planned) * 100, 2) if total_planned > 0 else 0

            worksheet.write(row, col, total_planned, bold_format)
            worksheet.write(row, col + 1, total_planned_post_percent, bold_format)

            worksheet.write(row, col + 2, total_practical, bold_format)
            worksheet.write(row, col + 4, total_difference, bold_format)
            worksheet.write(row, col + 5, total_variance, bold_format)

            row_total_grand_revenue_planned += total_planned
            row_total_grand_revenue_planned_post_percent += total_planned_post_percent

            row_total_grand_revenue_practical += total_practical
            row_total_grand_revenue_difference += total_difference
            row_total_grand_revenue_var_per_percent += total_variance

            col += 6
        worksheet.write(row, col, row_total_grand_revenue_planned, bold_format)
        worksheet.write(row, col + 1, row_total_grand_revenue_planned_post_percent, bold_format)

        worksheet.write(row, col + 2, row_total_grand_revenue_practical, bold_format)
        worksheet.write(row, col + 4, row_total_grand_revenue_difference, bold_format)
        worksheet.write(row, col + 5, row_total_grand_revenue_var_per_percent, bold_format)

        row += 1

        return_data = {"end_row": row, 'month_wise_totals': rev_month_wise_totals}

        return return_data

    def _format_xls(self, data, worksheet, workbook):
        bold_format = workbook.add_format({'bold': True, 'text_wrap': True})
        bold_format_key = workbook.add_format({'bold': True, 'text_wrap': True, 'bg_color': 'cyan', })
        center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FFC000', 'align': 'center', 'text_wrap': True, 'border': 1,
             'border_color': 'black'})
        grand_total_header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FCD5B4', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'border': 1, 'border_color': 'black'})
        grand_grand_total_header_format = workbook.add_format(
            {'bold': True, 'bg_color': 'green', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'border': 1, 'border_color': 'black'})
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})

        budget = data['budget']
        month_data = data['month']

        # Adding headers remains the same
        worksheet.write(0, 0, 'Particulars', header_format)
        col = 1

        for month in month_data:
            split_month_year = month.split('_')
            worksheet.merge_range(0, col, 0, col + 5, f"{MONTH_DICT.get(split_month_year[0])}-{split_month_year[1]}",
                                  grand_total_header_format)
            col += 6

        row = 0
        worksheet.merge_range(row, col, row, col + 5, 'Grand Total', grand_total_header_format)
        worksheet.write(row + 1, col, 'Budget', header_format)
        worksheet.write(row + 1, col + 1, '%', header_format)
        worksheet.write(row + 1, col + 2, 'Actual', header_format)
        worksheet.write(row + 1, col + 3, '%', header_format)
        worksheet.write(row + 1, col + 4, 'Difference', header_format)
        worksheet.write(row + 1, col + 5, 'Variance-%', header_format)

        # Add sub-headers for each month
        col = 1
        for _ in month_data:
            worksheet.write(row + 1, col, 'Budget', header_format)
            worksheet.write(row + 1, col + 1, '%', header_format)
            worksheet.write(row + 1, col + 2, 'Actual', header_format)
            worksheet.write(row + 1, col + 3, '%', header_format)
            worksheet.write(row + 1, col + 4, 'Difference', header_format)
            worksheet.write(row + 1, col + 5, 'Variance-%', header_format)
            col += 6

        # Write data rows
        row += 2
        # Initialize total variables
        grand_grand_total_budget = [0] * len(month_data)
        grand_grand_total_actual = [0] * len(month_data)
        grand_grand_total_difference = [0] * len(month_data)
        grand_grand_total_var_percent = [0] * len(month_data)

        total_initial = 0

        gross_profit_month_wise_totals = {
            month: {
                'planned': 0, 'practical': 0, 'difference': 0, 'var_percent': 0
            } for month in month_data
        }

        gross_operating_profit_month_wise_totals = deepcopy(gross_profit_month_wise_totals)
        gross_net_profit_before_tax_month_wise_totals = deepcopy(gross_profit_month_wise_totals)
        gross_net_profit_after_tax_month_wise_totals = deepcopy(gross_profit_month_wise_totals)
        gross_interest_income_month_wise_npbt_totals = deepcopy(gross_profit_month_wise_totals)
        gross_net_effective_tax_rate_month_wise_totals = deepcopy(gross_profit_month_wise_totals)

        # ================================ Revenue =========================================

        # for coa_data in total_revenue.items():

        """""
        Head type means either head is expense or revenue.
        Our purpose is to show negative data as positive.

        Example: 
            Expense is negative but we are going to show as positive

        So head_type should be "positive" or as it is. If positive given the we will use abs. 
        """

        # total_revenue = budget.get('Revenue', '')
        total_revenue = budget.get('revenue', '')
        rev_month_wise_totals = {}
        if total_revenue:
            revenue_data = self._head_wise_budget_format(
                worksheet=worksheet, start_row=row, month_data=month_data,
                head_name='Revenue', total_head_item=total_revenue,
                bold_format=bold_format, center_format=center_format,
                currency_format=currency_format
            )
            row = revenue_data['end_row']
            rev_month_wise_totals = revenue_data.get('month_wise_totals', {})

        # total_direct_cost = budget.get('Direct Cost', '')
        total_direct_cost = budget.get('direct_cost', '')
        direct_cost_month_wise_totals = {}
        if total_direct_cost:
            direct_cost_data = self._head_wise_budget_format(
                worksheet=worksheet, start_row=row, month_data=month_data,
                head_name='Direct Cost', head_type='positive',
                total_head_item=total_direct_cost,
                bold_format=bold_format, center_format=center_format,
                currency_format=currency_format
            )
            row = direct_cost_data['end_row']
            direct_cost_month_wise_totals = direct_cost_data['month_wise_totals']

        # total_cogs = budget.get('CoGS', '')
        total_cogs = budget.get('cogs', '')
        cogs_month_wise_totals = {}

        if total_cogs:
            cogs_data = self._head_wise_budget_format(worksheet=worksheet, start_row=row, month_data=month_data,
                                                      head_name='Costs of Goods Sold', total_head_item=total_cogs,
                                                      bold_format=bold_format, center_format=center_format,
                                                      currency_format=currency_format)
            row = cogs_data['end_row']
            cogs_month_wise_totals = cogs_data['month_wise_totals']

        # Selling & Administrative Expenses
        sade_month_wise_totals = {}
        # total_selling_administrative_expenses = budget.get('Selling & Administrative Expenses', '')
        total_selling_administrative_expenses = budget.get('sade', '')
        if total_selling_administrative_expenses:
            sade_data = self._head_wise_budget_format(worksheet=worksheet, start_row=row, month_data=month_data,
                                                      head_name='Selling & Administrative Expenses',
                                                      total_head_item=total_selling_administrative_expenses,
                                                      bold_format=bold_format, center_format=center_format,
                                                      currency_format=currency_format)
            row = sade_data['end_row']
            sade_month_wise_totals = sade_data['month_wise_totals']

        # ================ Gross Profit Calculation ================

        col = 0
        worksheet.write(row, col, "Gross Profit/(Loss)", bold_format)
        col += 1

        row_total_gross_profit_planned = 0
        row_total_gross_profit_practical = 0
        row_total_gross_profit_difference = 0
        row_total_gross_profit_var_per_percent = 0

        # Loop over each month to calculate gross profit
        for month in month_data:
            revenue_planned = rev_month_wise_totals.get(month, {}).get('planned', 0)
            revenue_practical = rev_month_wise_totals.get(month, {}).get('practical', 0)

            direct_cost_planned = direct_cost_month_wise_totals.get(month, {}).get('planned', 0)
            direct_cost_practical = direct_cost_month_wise_totals.get(month, {}).get('practical', 0)

            cogs_planned = cogs_month_wise_totals.get(month, {}).get('planned', 0)
            cogs_practical = cogs_month_wise_totals.get(month, {}).get('practical', 0)

            gross_profit_planned = revenue_planned - direct_cost_planned
            gross_profit_practical = revenue_practical - direct_cost_practical
            gross_profit_difference = gross_profit_practical - gross_profit_planned
            gross_profit_var_percent = (
                                               gross_profit_difference / gross_profit_planned) * 100 if gross_profit_planned > 0 else 0

            # Write the calculated gross profit values to the worksheet
            worksheet.write(row, col, gross_profit_planned, currency_format)
            worksheet.write(row, col + 2, gross_profit_practical, currency_format)
            worksheet.write(row, col + 4, gross_profit_difference, currency_format)
            worksheet.write(row, col + 5, gross_profit_var_percent, currency_format)

            # Update totals
            row_total_gross_profit_planned += gross_profit_planned
            row_total_gross_profit_practical += gross_profit_practical
            row_total_gross_profit_difference += gross_profit_difference
            row_total_gross_profit_var_per_percent += gross_profit_var_percent

            # store gross_profit_month_wise_totals
            gross_profit_month_wise_totals[month]['planned'] += gross_profit_planned
            gross_profit_month_wise_totals[month]['practical'] += gross_profit_practical
            gross_profit_month_wise_totals[month]['difference'] += gross_profit_difference
            gross_profit_month_wise_totals[month]['var_percent'] += gross_profit_var_percent

            col += 6

        # Write the grand total for Gross Profit(columns  wise after months -> to right)
        worksheet.write(row, col, row_total_gross_profit_planned, bold_format)
        worksheet.write(row, col + 2, row_total_gross_profit_practical, bold_format)
        worksheet.write(row, col + 4, row_total_gross_profit_difference, bold_format)
        worksheet.write(row, col + 5, row_total_gross_profit_var_per_percent, bold_format)

        row += 1

        # ================ Operating Profit / (Loss) Calculation ================
        # Operating Profit / (Loss) = Revenue Total - Selling & Administrative Expenses Total

        worksheet.write(row, 0, "Operating Profit/(Loss)", bold_format)
        col = 1

        row_total_operating_profit_planned = 0
        row_total_operating_profit_practical = 0
        row_total_operating_profit_difference = 0
        row_total_operating_profit_var_per_percent = 0

        # Loop over each month to calculate operating profit
        for month in month_data:
            revenue_planned = rev_month_wise_totals.get(month, {}).get('planned', 0)
            revenue_practical = rev_month_wise_totals.get(month, {}).get('practical', 0)

            direct_cost_planned = direct_cost_month_wise_totals.get(month, {}).get('planned', 0)
            direct_cost_practical = direct_cost_month_wise_totals.get(month, {}).get('practical', 0)

            sade_planned = sade_month_wise_totals.get(month, {}).get('planned', 0)
            sade_practical = sade_month_wise_totals.get(month, {}).get('practical', 0)

            operating_profit_planned = revenue_planned - direct_cost_planned - sade_planned
            operating_profit_practical = revenue_practical - direct_cost_practical - sade_practical
            operating_profit_difference = operating_profit_practical - operating_profit_planned
            operating_profit_var_percent = (
                (operating_profit_difference / operating_profit_planned) * 100
                if operating_profit_planned > 0 else 0
            )

            # Write the calculated operating profit values to the worksheet
            worksheet.write(row, col, operating_profit_planned, currency_format)
            worksheet.write(row, col + 2, operating_profit_practical, currency_format)
            worksheet.write(row, col + 4, operating_profit_difference, currency_format)
            worksheet.write(row, col + 5, operating_profit_var_percent, currency_format)

            # Update totals
            row_total_operating_profit_planned += operating_profit_planned
            row_total_operating_profit_practical += operating_profit_practical
            row_total_operating_profit_difference += operating_profit_difference
            row_total_operating_profit_var_per_percent += operating_profit_var_percent

            # store gross_operating_profit_month_wise_totals
            gross_operating_profit_month_wise_totals[month]['planned'] += operating_profit_planned
            gross_operating_profit_month_wise_totals[month]['practical'] += operating_profit_practical
            gross_operating_profit_month_wise_totals[month]['difference'] += operating_profit_difference
            gross_operating_profit_month_wise_totals[month]['var_percent'] += operating_profit_var_percent

            col += 6

        # Write the grand total for Operating Profit
        worksheet.write(row, col, row_total_operating_profit_planned, bold_format)
        worksheet.write(row, col + 2, row_total_operating_profit_practical, bold_format)
        worksheet.write(row, col + 4, row_total_operating_profit_difference, bold_format)
        worksheet.write(row, col + 5, row_total_operating_profit_var_per_percent, bold_format)

        row += 1  # Increment row for further calculations

        total_interest_expenses = budget.get('interest_income__ci', '')
        total_interest_expenses_monthly={}
        if total_interest_expenses:
            interest_data = self._head_wise_budget_format(worksheet=worksheet, start_row=row, month_data=month_data,
                                                      head_name='Interest Income/ (Expense) on Capital Investment',
                                                      total_head_item=total_interest_expenses,
                                                      bold_format=bold_format, center_format=center_format,
                                                      currency_format=currency_format)
            row = interest_data['end_row']
            total_interest_expenses_monthly = interest_data['month_wise_totals']


        # ================ Net Profit / (Loss) Before Tax Calculation ================
        worksheet.write(row, 0, "Net Profit/(Loss) Before Tax", bold_format)
        col = 1

        row_total_net_profit_planned = 0
        row_total_net_profit_practical = 0
        row_total_net_profit_difference = 0
        row_total_net_profit_var_per_percent = 0

        # Assuming that 'Interest Income / (Expense)' data exists in the budget under a specific key.
        # You can replace 'Interest Income / (Expense)' with the actual key used in the budget data.
        # interest_income_expense_data = budget.get('Interest Income / (Expense) on Capital Investment', {})
        interest_income_expense_data = budget.get('interest_income__ci', {})

        # Loop over each month to calculate net profit
        for month in month_data:
            operating_profit_planned = row_total_operating_profit_planned  # Already calculated
            operating_profit_practical = row_total_operating_profit_practical  # Already calculated
            revenue_planned = rev_month_wise_totals.get(month, {}).get('planned', 0)
            revenue_practical = rev_month_wise_totals.get(month, {}).get('practical', 0)

            direct_cost_planned = direct_cost_month_wise_totals.get(month, {}).get('planned', 0)
            direct_cost_practical = direct_cost_month_wise_totals.get(month, {}).get('practical', 0)

            sade_planned = sade_month_wise_totals.get(month, {}).get('planned', 0)
            sade_practical = sade_month_wise_totals.get(month, {}).get('practical', 0)
            interest_income_planned = total_interest_expenses_monthly.get(month, {}).get('planned', 0)
            interest_income_practical = total_interest_expenses_monthly.get(month, {}).get('practical', 0)

            # Net Profit Before Tax = Operating Profit + Interest Income (or subtract if it's an expense)
            net_profit_planned = revenue_planned - direct_cost_planned - sade_planned + interest_income_planned
            net_profit_practical = revenue_practical - direct_cost_practical - sade_practical + interest_income_practical
            net_profit_difference = net_profit_practical - net_profit_planned
            net_profit_var_percent = (net_profit_difference / net_profit_planned) * 100 if net_profit_planned > 0 else 0

            # store interest income-the npbt
            gross_interest_income_month_wise_npbt_totals[month]['planned'] += interest_income_planned

            # Write the calculated net profit values to the worksheet
            worksheet.write(row, col, net_profit_planned, currency_format)
            worksheet.write(row, col + 2, net_profit_practical, currency_format)
            worksheet.write(row, col + 4, net_profit_difference, currency_format)
            worksheet.write(row, col + 5, net_profit_var_percent, currency_format)

            # Update totals
            row_total_net_profit_planned += net_profit_planned
            row_total_net_profit_practical += net_profit_practical
            row_total_net_profit_difference += net_profit_difference
            row_total_net_profit_var_per_percent += net_profit_var_percent

            # store Net Profit before Tax total
            gross_net_profit_before_tax_month_wise_totals[month]['planned'] += net_profit_planned
            gross_net_profit_before_tax_month_wise_totals[month]['practical'] += net_profit_practical
            gross_net_profit_before_tax_month_wise_totals[month]['difference'] += net_profit_difference
            gross_net_profit_before_tax_month_wise_totals[month]['var_percent'] += net_profit_var_percent

            col += 6

        # Write the grand total for Net Profit Before Tax
        worksheet.write(row, col, row_total_net_profit_planned, bold_format)
        worksheet.write(row, col + 2, row_total_net_profit_practical, bold_format)
        worksheet.write(row, col + 4, row_total_net_profit_difference, bold_format)
        worksheet.write(row, col + 5, row_total_net_profit_var_per_percent, bold_format)

        row += 1  # Increment row for further calculations

        # ================ Net Profit / (Loss) After Tax Calculation ================
        # Assuming this row is calculated after Net Profit Before Tax

        total_tax_expenses = budget.get('itp', '')
        income_tax_month_wise_totals = {}
        if total_tax_expenses:
            tax_data = self._head_wise_budget_format(worksheet=worksheet, start_row=row, month_data=month_data,
                                                          head_name='Income Tax Provision',
                                                          total_head_item=total_tax_expenses,
                                                          bold_format=bold_format, center_format=center_format,
                                                          currency_format=currency_format)
            row = tax_data['end_row']
            income_tax_month_wise_totals = tax_data['month_wise_totals']



        worksheet.write(row, 0, "Net Profit/(Loss) After Tax", bold_format)
        col = 1

        row_total_net_profit_after_tax_planned = 0
        row_total_net_profit_after_tax_practical = 0
        row_total_net_profit_after_tax_difference = 0
        row_total_net_profit_after_tax_var_per_percent = 0

        # Assuming that 'Income Tax Provision' data exists in the budget under a specific key.
        # income_tax_provision_data = budget.get('Income Tax Provision', {})
        income_tax_provision_data = budget.get('itp', {})


        # Margin data place
        gross_profit__budget_margin = 0

        # Loop over each month to calculate net profit after tax
        for month in month_data:
            net_profit_before_tax_planned = row_total_net_profit_planned  # Already calculated
            net_profit_before_tax_practical = row_total_net_profit_practical  # Already calculated
            revenue_planned = rev_month_wise_totals.get(month, {}).get('planned', 0)
            revenue_practical = rev_month_wise_totals.get(month, {}).get('practical', 0)

            direct_cost_planned = direct_cost_month_wise_totals.get(month, {}).get('planned', 0)
            direct_cost_practical = direct_cost_month_wise_totals.get(month, {}).get('practical', 0)

            sade_planned = sade_month_wise_totals.get(month, {}).get('planned', 0)
            sade_practical = sade_month_wise_totals.get(month, {}).get('practical', 0)
            interest_income_planned = total_interest_expenses_monthly.get(month, {}).get('planned', 0)
            interest_income_practical = total_interest_expenses_monthly.get(month, {}).get('practical', 0)

            income_tax_provision_planned = income_tax_month_wise_totals.get(month, {}).get('planned', 0)
            income_tax_provision_practical = income_tax_month_wise_totals.get(month, {}).get('practical', 0)

            gross_net_effective_tax_rate_month_wise_totals[month]['planned'] += income_tax_provision_planned
            gross_net_effective_tax_rate_month_wise_totals[month]['practical'] += income_tax_provision_practical

            # Net Profit After Tax = Net Profit Before Tax - Income Tax Provision
            net_profit_after_tax_planned = revenue_planned - direct_cost_planned - sade_planned + interest_income_planned- income_tax_provision_planned
            net_profit_after_tax_practical = revenue_practical - direct_cost_practical - sade_practical + interest_income_practical - income_tax_provision_practical
            net_profit_after_tax_difference = net_profit_after_tax_practical - net_profit_after_tax_planned
            net_profit_after_tax_var_percent = (
                (net_profit_after_tax_difference / net_profit_after_tax_planned) * 100
                if net_profit_after_tax_planned > 0 else 0
            )

            # Write the calculated net profit after tax values to the worksheet
            worksheet.write(row, col, net_profit_after_tax_planned, currency_format)
            worksheet.write(row, col + 2, net_profit_after_tax_practical, currency_format)
            worksheet.write(row, col + 4, net_profit_after_tax_difference, currency_format)
            worksheet.write(row, col + 5, net_profit_after_tax_var_percent, currency_format)

            # Update totals
            row_total_net_profit_after_tax_planned += net_profit_after_tax_planned
            row_total_net_profit_after_tax_practical += net_profit_after_tax_practical
            row_total_net_profit_after_tax_difference += net_profit_after_tax_difference
            row_total_net_profit_after_tax_var_per_percent += net_profit_after_tax_var_percent

            # storing the values of net total after tax
            gross_net_profit_after_tax_month_wise_totals[month]['planned'] += net_profit_after_tax_planned
            gross_net_profit_after_tax_month_wise_totals[month]['practical'] += net_profit_after_tax_practical
            gross_net_profit_after_tax_month_wise_totals[month]['difference'] += net_profit_after_tax_difference
            gross_net_profit_after_tax_month_wise_totals[month]['var_percent'] += net_profit_after_tax_var_percent

            # Margin data place
            # gross_profit_margin = Gross Profit/ total revenue
            gross_profit__budget_margin = (
                (gross_profit_month_wise_totals.get(month, {}).get('planned', 0) /
                 rev_month_wise_totals.get(month, {}).get('planned', 1)) * 100
                if rev_month_wise_totals.get(month, {}).get('planned', 0) > 0 else 0
            )

            operating_profit__budget_margin = (gross_operating_profit_month_wise_totals.get(month, {}).get('planned',
                                                                                                           0) / rev_month_wise_totals.get(
                month, {}).get('planned', 1)) * 100 if rev_month_wise_totals.get(month, {}).get('planned', 0) > 0 else 0

            gross_net_profit_before_ta__budget_margin = (gross_net_profit_before_tax_month_wise_totals.get(month,
                                                                                                           {}).get(
                'planned', 0) / rev_month_wise_totals.get(month, {}).get('planned',
                                                                         1)) * 100 if rev_month_wise_totals.get(month,
                                                                                                                {}).get(
                'planned', 0) > 0 else 0
            gross_net_profit_after_tax__budget_margin = (gross_net_profit_after_tax_month_wise_totals.get(month,
                                                                                                          {}).get(
                'planned', 0) / rev_month_wise_totals.get(month, {}).get('planned',
                                                                         1)) * 100 if rev_month_wise_totals.get(month,
                                                                                                                {}).get(
                'planned', 0) > 0 else 0
            gross_interest_income__budget_margin = (gross_interest_income_month_wise_npbt_totals.get(month, {}).get(
                'planned', 0) / gross_net_profit_before_tax_month_wise_totals.get(month, {}).get('planned',
                                                                                                 1)) * 100 if gross_net_profit_before_tax_month_wise_totals.get(
                month, {}).get('planned', 0) > 0 else 0
            gross_effective_tax_rate__budget_margin = (gross_net_effective_tax_rate_month_wise_totals.get(month,
                                                                                                          {}).get(
                'planned', 0) / gross_net_profit_before_tax_month_wise_totals.get(month, {}).get('planned',
                                                                                                 1)) * 100 if gross_net_profit_before_tax_month_wise_totals.get(
                month, {}).get('planned', 0) > 0 else 0

            gp_row = row + 2
            worksheet.write(gp_row + 1, col, f'{"%.2f" % gross_profit__budget_margin} %', currency_format)
            worksheet.write(gp_row + 2, col, f'{"%.2f" % operating_profit__budget_margin} %', currency_format)
            worksheet.write(gp_row + 3, col, f'{"%.2f" % gross_net_profit_before_ta__budget_margin} %', currency_format)
            worksheet.write(gp_row + 4, col, f'{"%.2f" % gross_net_profit_after_tax__budget_margin} %', currency_format)
            worksheet.write(gp_row + 5, col, f'{"%.2f" % gross_interest_income__budget_margin} %', currency_format)
            worksheet.write(gp_row + 6, col, f'{"%.2f" % gross_effective_tax_rate__budget_margin} %', currency_format)
            col += 6

        # Write the grand total for Net Profit After Tax
        worksheet.write(row, col, row_total_net_profit_after_tax_planned, bold_format)
        worksheet.write(row, col + 2, row_total_net_profit_after_tax_practical, bold_format)
        worksheet.write(row, col + 4, row_total_net_profit_after_tax_difference, bold_format)
        worksheet.write(row, col + 5, row_total_net_profit_after_tax_var_per_percent, bold_format)

        row += 1  # Increment row for further calculations

        margin_col = 0
        worksheet.write(row + 1, margin_col, 'Key Ratios:', bold_format_key)

        worksheet.write(row + 2, margin_col, 'Gross Profit Margin', bold_format)
        worksheet.write(row + 3, margin_col, 'Operating Profit Margin', bold_format)
        worksheet.write(row + 4, margin_col, 'Net Profit before Tax Margin', bold_format)
        worksheet.write(row + 5, margin_col, 'Net Profit after Tax Margin', bold_format)
        worksheet.write(row + 6, margin_col, 'Interest Income/(Expense) as a % of NPBT', bold_format)
        worksheet.write(row + 7, margin_col, 'Effective Tax Rate', bold_format)

        # Till Now updated Row:
        row = row + 7
        # row and col size adjusting:
        for down_row in range(0, row + 1):
            worksheet.set_row(down_row, 30)

        for each_col in range(0, col):
            worksheet.set_column(each_col, each_col, 12)

    def _get_budget_data(self):
        budget_lines = self.crossovered_budget_line

        # Unique set of month-year combinations
        month_year_set = set(f"{str(line['month']).zfill(2)}_{line['year']}" for line in budget_lines)

        # Sort the unique month-year combinations
        month_year_set = set(
            f"{str(line['month']).zfill(2)}_{line['year']}"
            for line in budget_lines
            if line['month'] and line['year']  # Ensure both month and year exist
        )

        # Sort the unique month-year combinations
        sorted_month_year = sorted(
            month_year_set,
            key=lambda x: (int(x.split('_')[1]), int(x.split('_')[0]))  # Sort by year, then month
        )

        # return sorted_month_year

        # Initialize the nested dictionary
        nested_budget = {}

        # Populate the nested dictionary
        for line in budget_lines:
            # head = line.account_head.name
            budgetary_position = line.general_budget_id
            head = line.account_head_name
            if budgetary_position:
                coa = line.general_budget_id.name
            else:
                coa = line.account_id.name
            month = line.month

            # Initialize head level if it doesn't exist
            if head not in nested_budget:
                nested_budget[head] = {}

            # Initialize COA level if it doesn't exist
            if coa not in nested_budget[head]:
                nested_budget[head][coa] = {}

            # Initialize month level if it doesn't exist
            if month not in nested_budget[head][coa]:
                nested_budget[head][coa][month] = {
                    'planned_amount': 0,
                    'practical_amount': 0,
                    'percentage': 0,
                    'date_to': line.date_to  # Start with the current line's `date_to`
                }

            # Accumulate values for the month
            nested_budget[head][coa][month]['planned_amount'] += line.planned_amount
            nested_budget[head][coa][month]['practical_amount'] += line.practical_amount
            nested_budget[head][coa][month]['percentage'] += line.percentage

            # Update date_to if the current line's date_to is later
            if line.date_to > nested_budget[head][coa][month]['date_to']:
                nested_budget[head][coa][month]['date_to'] = line.date_to

        # Return structured budget and sorted months
        return {'budget': nested_budget, 'month': sorted_month_year}

    def get_xlsx_report(self):
        data = self._get_budget_data()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()

        self._format_xls(data, sheet, workbook)
        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create({
            'name': f"Budgeted Profit and Loss Statement- {_('XLSX report')}",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def prepare_capex_xls_data(self) -> dict:
        """Prepare `budget_line` data for capex xlsx data and return as dict
        NOTE:: Need to work on ``budget_percentage`` or need to calculate this variable value.
        """

        budget_line = self.crossovered_budget_line
        row_data_dict = {}
        grouped_data = {}
        month_list = []
        for line in budget_line:
            if line.account_head.name not in grouped_data:
                grouped_data[line.account_head.name] = []
            grouped_data[line.account_head.name].append(line)
            # Append month items in list for header
            # month_list.append(line.month)

            # Updated row data month wise
        for head_name, lines in grouped_data.items():
            for line in lines:
                month_list.append(f'{MONTH_DICT.get(line.month)}_{line.year}')
                row_data_dict.update(
                    {
                        f'{MONTH_DICT.get(line.month)}_{line.year}_{head_name}': {
                            'month': line.month,
                            'year': line.year,
                            'account_head': head_name,
                            'account_name': line.account_id.name,
                            # 'account_head': line.account_head_name,
                            'budget': line.planned_amount,
                            'budget_percentage': 0,
                            'actual': line.practical_amount,
                            'actual_percentage': ((line.practical_amount * 100) / line.planned_amount),
                            'difference': line.planned_amount - line.practical_amount if line.practical_amount != 0 else 0,
                            'Variance_percentage': 100 - ((line.practical_amount * 100) / line.planned_amount),
                        }
                    }
                )
        # update month index in data dict
        # row_data_dict.update({'month_name_list': month_list})
        return row_data_dict, list(dict.fromkeys(month_list))

    @staticmethod
    def _format_capex_xls(data, month_set, sheet, workbook):
        """This script generates an Excel report for the Budgeted Capital Expenditure of BRAC AI Enterprises."""

        # Define formats for header and numbers
        header_format = workbook.add_format(
            {
                'bg_color': '#FFC000',
                'valign': 'vcenter',
                'text_wrap': True,
                'border': 1,
                'border_color': 'black'
            }
        )
        sub_header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D3D3D3',
            'border': 1
        })
        number_format = workbook.add_format({'num_format': '#,##0.00'})

        # particulars header
        sheet.merge_range(0, 0, 0, 5, 'BRAC AI  Enterprises', header_format)
        sheet.merge_range(1, 0, 1, 5, 'Budgeted Capital Expenditure 2024-25 - Mymensingh', header_format)
        sheet.merge_range(0, 6, 1, 10, 'CapEx_2024-25 (Mymensingh)', header_format)
        # Set Row Height
        sheet.set_row(0, 25)
        sheet.set_row(1, 25)

        """Prepare sub header"""
        sheet.merge_range(2, 0, 3, 0, 'SL. No.', sub_header_format)
        sheet.merge_range(2, 1, 3, 1, 'Heads of Expenditure', sub_header_format)
        sheet.merge_range(2, 2, 3, 2, 'Account of Expenditure', sub_header_format)
        # Set Column Width
        sheet.set_column(2, 2, len('Account of Expenditure') + 5, None)

        # Here goes to dynamic month name
        # month_name_list = [MONTH_DICT.get(name) for name in data.get('month_name_list')]
        month_name_list = list(month_set)
        month_col = 3
        month_col_dict = {month_name_list[i]: month_col + i * 6 for i in range(len(month_name_list))}
        for _, month_name in enumerate(month_name_list, start=2):
            # sheet.merge_range(2, 2, 2, 7, 'May-2024', sub_header_format)
            sheet.merge_range(2, month_col, 2, month_col + 5, month_name, sub_header_format)
            # Here goes to dynamic month name wise subtitle
            headers = ['Budget', '%', 'Actual', '%', 'Difference', 'Variance-%']
            for col, header in enumerate(headers, start=month_col):
                sheet.write(3, col, header, sub_header_format)
                sheet.set_column(col, col, len(header) + 5, None)
            month_col += 6
        """End Prepare sub header"""

        """Write row value here for SL and Heads of Expenditure"""
        col_index = 0
        row_index = 1
        for index, row_data in enumerate(data, start=4):
            sheet.write(index, col_index, row_index)
            sheet.write(index, col_index + 1, data.get(row_data, {}).get('account_head', 'N/A'))
            sheet.write(index, col_index + 2, data.get(row_data, {}).get('account_name', 'N/A'))
            row_index += 1

        """Writes budget-related 
        (budget, budget_percentage, actual, actual_percentage, difference, and Variance_percentage)
        data to a spreadsheet based on month.
        """
        col2_index = 3
        for index, row_data in enumerate(data, start=4):
            r_data = row_data.rsplit("_", 1)[0]
            col2_index = month_col_dict.get(r_data, 3)
            sheet.write(index, col2_index, data.get(row_data, {}).get('budget', 'N/A') or 'N/A')
            sheet.write(index, col2_index + 1, data.get(row_data, {}).get('budget_percentage', 'N/A'))
            sheet.write(index, col2_index + 2, data.get(row_data, {}).get('actual', 'N/A'))
            sheet.write(index, col2_index + 3, data.get(row_data, {}).get('actual_percentage', 'N/A'))
            sheet.write(index, col2_index + 4, data.get(row_data, {}).get('difference', 'N/A'))
            sheet.write(index, col2_index + 5, data.get(row_data, {}).get('Variance_percentage', 'N/A'))
            col2_index += 6

    def generate_capex_xlsx_report(self):
        """This function encapsulates the entire process of generating a CapEx budget report in Excel format,
        formatting it, saving/downloading the report.
        """
        data, month_set = self.prepare_capex_xls_data()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        # Add Work Sheet with name
        sheet = workbook.add_worksheet('CAPEX Budget Report')

        self._format_capex_xls(data, month_set, sheet, workbook)
        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create({
            'name': f"CAPEX Budget Report- {_('XLSX report')}",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }


class BracAccountBudgetLines(models.Model):
    _inherit = 'crossovered.budget.lines'

    MONTH_SELECTION = [
        ('01', 'January'), ('02', 'February'), ('03', 'March'), ('04', 'April'),
        ('05', 'May'), ('06', 'June'), ('07', 'July'), ('08', 'August'),
        ('09', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
    ]

    account_head = fields.Many2one('crossovered.budget.account.head', string="Account Head")
    # account_head_id = fields.Many2one('crossovered.budget.account.head')
    # account_head_name = fields.Selection(related='account_head.account_head_name', store=True)
    acc_head_names = [
        ('revenue', 'Revenue'),
        ('direct_cost', 'Direct Cost'),
        ('cogs', 'CoGS'),
        ('sade', 'Selling & Administrative Expenses'),
        ('interest_income__ci', 'Interest Income / (Expense) on Capital Investment'),
        ('itp', 'Income Tax Provision '),
        ('others', 'Others'),
    ]

    account_head_name = fields.Selection(acc_head_names, default='revenue', string="Account Head-Name", store=True)

    account_id = fields.Many2one('account.account', "Account",
                                 # check_company=True,
                                 domain="[('deprecated', '=', False)]")

    month = fields.Selection(MONTH_SELECTION, string="Month", default=datetime.now().strftime("%m"), required=True)
    year = fields.Integer(string="Year", default=lambda self: datetime.now().year)

    @api.onchange('month', 'year')
    def _onchange_month(self):
        if self.month and self.year:
            month_int = int(self.month)
            _, last_day = calendar.monthrange(self.year, month_int)
            self.date_from = datetime(self.year, month_int, 1).date()
            self.date_to = datetime(self.year, month_int, last_day).date()
        else:
            self.date_from = False
            self.date_to = False

    @api.constrains('general_budget_id', 'analytic_account_id', 'account_id')
    def _must_have_analytical_or_budgetary_or_both(self):
        for record in self:
            if not record.analytic_account_id and not record.general_budget_id and not record.account_id:
                raise ValidationError(
                    _("You have to enter at least a budgetary position or analytic account or account on a budget line."))

    # def _compute_practical_amount(self):
    #     # super()._compute_practical_amount()
    #     for line in self:
    #         acc_ids = line.account_id.ids
    #         date_to = line.date_to
    #         date_from = line.date_from
    #         if line.analytic_account_id.id:
    #             analytic_line_obj = self.env['account.analytic.line']
    #             domain = [('account_id', '=', line.analytic_account_id.id),
    #                       ('date', '>=', date_from),
    #                       ('date', '<=', date_to),
    #                       ]
    #             if acc_ids:
    #                 domain += [('general_account_id', 'in', acc_ids)]
    #
    #             where_query = analytic_line_obj._where_calc(domain)
    #             analytic_line_obj._apply_ir_rules(where_query, 'read')
    #             from_clause, where_clause, where_clause_params = where_query.get_sql()
    #             select = "SELECT SUM(amount) from " + from_clause + " where " + where_clause
    #
    #         else:
    #             aml_obj = self.env['account.move.line']
    #             domain = [('account_id', 'in',
    #                        line.account_id.ids),
    #                       ('date', '>=', date_from),
    #                       ('date', '<=', date_to),
    #                       ('parent_state', '=', 'posted')
    #                       ]
    #             where_query = aml_obj._where_calc(domain)
    #             aml_obj._apply_ir_rules(where_query, 'read')
    #             from_clause, where_clause, where_clause_params = where_query.get_sql()
    #             select = "SELECT sum(credit)-sum(debit) from " + from_clause + " where " + where_clause
    #
    #         self.env.cr.execute(select, where_clause_params)
    #         line.practical_amount = self.env.cr.fetchone()[0] or 0.0

    # def _compute_practical_amount(self):
    #     for line in self:
    #         practical_amount = 0.0
    #         date_from = line.date_from
    #         date_to = line.date_to
    #
    #         if line.general_budget_id and line.analytic_account_id:
    #             # case 1: if user selects both budgetary position and analytic account
    #             account_ids = line.general_budget_id.account_ids.ids
    #             domain = [
    #                 ('account_id', '=', line.analytic_account_id.id),
    #                 ('general_account_id', 'in', account_ids),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to)
    #             ]
    #             analytic_lines = self.env['account.analytic.line'].sudo().search(domain)
    #             practical_amount = sum(analytic_line.amount for analytic_line in analytic_lines)
    #         elif line.account_id:
    #             # case 4: if user selects only account
    #             domain = [
    #                 ('account_id', '=', line.account_id.id),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to),
    #                 ('parent_state', '=', 'posted')
    #             ]
    #             aml_lines = self.env['account.move.line'].sudo().search(domain)
    #             if line.account_head_name == 'revenue':
    #                 practical_amount = sum(aml.credit - aml.debit for aml in aml_lines)
    #             else:
    #                 practical_amount = sum(aml.debit - aml.credit for aml in aml_lines)
    #
    #         elif line.general_budget_id:
    #             # case 2: if user selects only budgetary position
    #             account_ids = line.general_budget_id.account_ids.ids
    #             domain = [
    #                 ('account_id', 'in', account_ids),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to),
    #                 ('parent_state', '=', 'posted')
    #             ]
    #             aml_lines = self.env['account.move.line'].sudo().search(domain)
    #             if line.account_head_name == 'revenue':
    #                 practical_amount = sum(aml.credit - aml.debit for aml in aml_lines)
    #             else:
    #                 practical_amount = sum(aml.debit - aml.credit for aml in aml_lines)
    #
    #         elif line.account_id and line.analytic_account_id:
    #             # case 3: if user selects only analytic account
    #             domain = [
    #                 ('account_id', '=', line.analytic_account_id.id),
    #                 ('general_account_id', '=', line.account_id.id),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to)
    #             ]
    #             analytic_lines = self.env['account.analytic.line'].sudo().search(domain)
    #             practical_amount = sum(analytic_line.amount for analytic_line in analytic_lines)
    #         else:
    #             # case 5: if user doesn't select anything
    #             practical_amount = 0.0
    #
    #         line.practical_amount = practical_amount

    # def _compute_practical_amount(self):
    #     for line in self:
    #         if line.crossovered_budget_id.budget_type == 'budget_profitloss':
    #             practical_amount = 0.0
    #             date_from = line.date_from
    #             date_to = line.date_to
    #
    #             if line.general_budget_id and line.analytic_account_id:
    #                 # case 1: if user selects both budgetary position and analytic account -> Farhan
    #                 account_ids = line.general_budget_id.account_ids.ids
    #                 domain = [
    #                     ('account_id', '=', line.analytic_account_id.id),
    #                     ('general_account_id', 'in', account_ids),
    #                     ('date', '>=', date_from),
    #                     ('date', '<=', date_to)
    #                 ]
    #                 analytic_lines = self.env['account.analytic.line'].sudo().search(domain)
    #                 practical_amount = sum(analytic_line.amount for analytic_line in analytic_lines)
    #
    #             elif line.account_id and not line.analytic_account_id:
    #                 # case 2: if user selects only account
    #                 domain = [
    #                     ('account_id', '=', line.account_id.id),
    #                     ('date', '>=', date_from),
    #                     ('date', '<=', date_to),
    #                     ('parent_state', '=', 'posted')
    #                 ]
    #                 aml_lines = self.env['account.move.line'].sudo().search(domain)
    #                 if line.account_id.account_type in ['income', 'income_other']:
    #                     practical_amount = sum(aml.credit - aml.debit for aml in aml_lines)
    #                 else:
    #                     practical_amount = sum(aml.debit - aml.credit for aml in aml_lines)
    #
    #             elif line.general_budget_id:
    #                 # case 3: if user selects only budgetary position
    #                 account_ids = line.general_budget_id.account_ids.ids
    #                 domain = [
    #                     ('account_id', 'in', account_ids),
    #                     ('date', '>=', date_from),
    #                     ('date', '<=', date_to),
    #                     ('parent_state', '=', 'posted')
    #                 ]
    #                 aml_lines = self.env['account.move.line'].sudo().search(domain)
    #                 if line.account_id.account_type in ['income', 'income_other']:
    #                     practical_amount = sum(aml.credit - aml.debit for aml in aml_lines)
    #                 else:
    #                     practical_amount = sum(aml.debit - aml.credit for aml in aml_lines)
    #
    #             elif line.account_id and line.analytic_account_id:
    #                 # case 4: if user selects only analytic account
    #                 domain = [
    #                     ('account_id', '=', line.analytic_account_id.id),
    #                     ('general_account_id', '=', line.account_id.id),
    #                     ('date', '>=', date_from),
    #                     ('date', '<=', date_to)
    #                 ]
    #                 analytic_lines = self.env['account.analytic.line'].sudo().search(domain)
    #                 practical_amount = sum(analytic_line.amount for analytic_line in analytic_lines)
    #
    #             else:
    #                 # case 5: if user doesn't select anything
    #                 practical_amount = 0.0
    #
    #             line.practical_amount = practical_amount
    #
    #         elif line.crossovered_budget_id.budget_type == 'budget_opex':
    #             practical_amount = 0.0
    #             date_from = line.date_from
    #             date_to = line.date_to
    #             if line.account_id and line.analytic_account_id:
    #                 domain = [
    #                     ('account_id', '=', line.analytic_account_id.id),
    #                     ('general_account_id', '=', line.account_id.id),
    #                     ('date', '>=', date_from),
    #                     ('date', '<=', date_to)
    #                 ]
    #                 analytic_lines = self.env['account.analytic.line'].sudo().search(domain)
    #                 practical_amount = sum(analytic_line.amount for analytic_line in analytic_lines)
    #
    #             elif line.account_id and not line.analytic_account_id:
    #                 domain = [
    #                     ('account_id', '=', line.account_id.id),
    #                     ('date', '>=', date_from),
    #                     ('date', '<=', date_to),
    #                     ('parent_state', '=', 'posted')
    #                 ]
    #                 aml_lines = self.env['account.move.line'].sudo().search(domain)
    #                 practical_amount = sum(aml.debit - aml.credit for aml in aml_lines)
    #
    #             else:
    #                 practical_amount = 0.0
    #
    #             line.practical_amount = practical_amount
    #
    #         else:
    #             line.practical_amount = 0.0

    def _compute_practical_amount(self):
        for line in self:
            line.practical_amount = 0.0

            budget_type = line.crossovered_budget_id.budget_type
            date_from = line.date_from
            date_to = line.date_to

            if not date_from or not date_to:
                continue

            if budget_type == 'budget_profitloss':
                line.practical_amount = self._compute_pl_amount(line, date_from, date_to)

            elif budget_type == 'budget_opex':
                line.practical_amount = self._compute_opex_amount(line, date_from, date_to)

    def _compute_pl_amount(self, line, date_from, date_to):
        domain_aml = [('date', '>=', date_from), ('date', '<=', date_to), ('parent_state', '=', 'posted')]
        domain_analytic = [('date', '>=', date_from), ('date', '<=', date_to)]

        if line.general_budget_id and line.analytic_account_id:
            # case 1: If there are both analytic account and budgetary position selected -> Farhan
            domain_analytic += [
                ('account_id', '=', line.analytic_account_id.id),
                ('general_account_id', 'in', line.general_budget_id.account_ids.ids),
            ]
            amount = sum(line.amount for line in self.env['account.analytic.line'].sudo().search(domain_analytic))
            if line.account_head_name in ['sade', 'direct_cost', 'itp']:
                actual_amount = ((-1) * amount)
            else:
                actual_amount = amount

            return actual_amount

        elif line.account_id and not line.analytic_account_id:
            # case 2: If there is only account selected -> Farhan
            domain_aml += [('account_id', '=', line.account_id.id)]
            amls = self.env['account.move.line'].sudo().search(domain_aml)
            return sum((aml.credit - aml.debit) if line.account_id.account_type in ['income', 'income_other']
                       else (aml.debit - aml.credit) for aml in amls)

        elif line.general_budget_id:
            # case 3: If there is only budgetary position selected -> Farhan
            domain_aml += [('account_id', 'in', line.general_budget_id.account_ids.ids)]
            amls = self.env['account.move.line'].sudo().search(domain_aml)
            return sum((aml.credit - aml.debit) if aml.account_id.account_type in ['income', 'income_other']
                       else (aml.debit - aml.credit) for aml in amls)

        elif line.account_id and line.analytic_account_id:
            # case 4: If there are both analytic account and account selected -> Farhan
            domain_analytic += [
                ('account_id', '=', line.analytic_account_id.id),
                ('general_account_id', '=', line.account_id.id),
            ]
            amount = sum(line.amount for line in self.env['account.analytic.line'].sudo().search(domain_analytic))
            if line.account_head_name in ['sade', 'direct_cost', 'itp']:
                actual_amount = ((-1) * amount)
            else:
                actual_amount = amount

            return actual_amount

        return 0.0

    def _compute_opex_amount(self, line, date_from, date_to):
        domain_aml = [('date', '>=', date_from), ('date', '<=', date_to), ('parent_state', '=', 'posted')]
        domain_analytic = [('date', '>=', date_from), ('date', '<=', date_to)]

        if line.account_id and line.analytic_account_id:
            domain_analytic += [
                ('account_id', '=', line.analytic_account_id.id),
                ('general_account_id', '=', line.account_id.id),
            ]
            return sum(line.amount for line in self.env['account.analytic.line'].sudo().search(domain_analytic))

        elif line.account_id:
            domain_aml += [('account_id', '=', line.account_id.id)]
            amls = self.env['account.move.line'].sudo().search(domain_aml)
            return sum(aml.debit - aml.credit for aml in amls)

        return 0.0


    def action_open_practical_budget_entries(self):
        self.ensure_one()

        domain = [
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('parent_state', '=', 'posted'),
        ]

        if self.general_budget_id:
            account_ids = self.general_budget_id.account_ids.ids
            if account_ids:
                domain.append(('account_id', 'in', account_ids))
            else:
                domain.append(('id', '=', False))
        elif self.account_id:
            domain.append(('account_id', '=', self.account_id.id))
        else:
            domain.append(('id', '=', False))

        return {
            'name': 'Practical Budget Entries',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree',
            'res_model': 'account.move.line',
            'domain': domain,
            'context': {'create': False, 'edit': False, 'delete': False},
            'target': 'current',
        }
