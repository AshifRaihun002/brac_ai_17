# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import date
import calendar


class InheritPurchaseReq(models.Model):
    _inherit = 'brac.purchase.requisition'

    budget_type = fields.Selection([('capex', 'CAPEX'), ('opex', 'OPEX')], default='opex', string='Budget Type')
    capex_budget_id = fields.Many2one('brac.capex.budget', string='CAPEX Budget')
    is_exceeding_budget = fields.Boolean(string="Exceeded budget", default=False, compute='_compute_budget_exceeding')

    # @api.depends('capex_budget_id')
    # def _compute_budget_type(self):
    #     for rec in self:
    #         if rec.capex_budget_id:
    #             rec.budget_type = 'capex'
    #         else:
    #             rec.budget_type = 'opex'

    # @api.onchange('line_ids.is_exceeding_budget')
    # def onchange_is_exceding(self):
    #     for rec in self:
    #         if any([rec.line_ids.is_exceeding_budget]):
    #             rec.is_exceeding_budget = True
    #         else:
    #             rec.is_exceeding_budget = False

    @api.depends('line_ids.is_exceeding_budget')
    def _compute_budget_exceeding(self):
        for rec in self:
            if rec.budget_type == 'opex':
                rec.is_exceeding_budget = False
                break
            for line in rec.line_ids:
                line._compute_exceeding_budget()
            if any(rec.line_ids.mapped('is_exceeding_budget')):
                rec.is_exceeding_budget = True
            else:
                rec.is_exceeding_budget = False


class InheritPurchasereqLine(models.Model):
    _inherit = 'brac.purchase.requisition.line'

    is_exceeding_budget = fields.Boolean(string="Exceeded budget", default=False, compute='_compute_exceeding_budget')
    capex_budget_id = fields.Many2one('brac.capex.budget', string='CAPEX Budget',
                                      related='requisition_id.capex_budget_id')
    budget_type = fields.Selection([('capex', 'CAPEX'), ('opex', 'OPEX')], default='opex', string='Budget Type',
                                   related='requisition_id.budget_type')

    @api.depends('product_uom_qty', 'product_id','budget_type','requisition_id.budget_type')
    def _compute_exceeding_budget(self):
        for rec in self:
            if rec.product_uom_qty and rec.product_id:
                rec.is_exceeding_budget = False
                if rec.budget_type == 'opex':
                    continue
                fiscal_id = self.env['account.fiscal.year'].sudo().search(
                    [('date_from', '<=', rec.requisition_id.requisition_date),
                     ('date_to', '>=', rec.requisition_id.requisition_date)])
                if fiscal_id:
                    budget_line_ids = self.env['brac.capex.budget.line'].sudo().search(
                        [('budget_id.fiscal_id', '=', fiscal_id.id), ('product_id', '=', rec.product_id.id),
                         ('budget_id.state', '=', 'approved')])
                    if budget_line_ids:
                        rec.requisition_id.capex_budget_id = budget_line_ids[0].budget_id.id
                    budget_quantity = sum(self.env['brac.capex.budget.line'].sudo().search(
                        [('budget_id.fiscal_id', '=', fiscal_id.id), ('product_id', '=', rec.product_id.id),
                         ('budget_id.state', '=', 'approved')]).mapped(
                        'quantity'))
                    if budget_quantity != 0:
                        req_quantity = sum(rec.search(
                            [('requisition_id.requisition_date', '>=', fiscal_id.date_from),
                             ('requisition_id.requisition_date', '<=', fiscal_id.date_to),
                             ('product_id', '=', rec.product_id.id),
                             ('state', '=', 'done')]).mapped(
                            'product_uom_qty'))
                        if req_quantity + rec.product_uom_qty > budget_quantity:
                            rec.is_exceeding_budget = True


class CapexBudgetLine(models.Model):
    _inherit = 'brac.capex.budget.line'

    requisition_ids = fields.One2many('brac.purchase.requisition', 'capex_budget_id', string='Purchase Requisitions')
    requisition_quantity = fields.Float(string="Requisition Quantity", compute='_compute_requisition_quantity')

    @api.depends('product_id', 'month')
    def _compute_requisition_quantity(self):
        requisition_sudo = self.env['brac.purchase.requisition.line']
        for record in self:
            record.requisition_quantity = 0
            if record.month and record.product_id:
                from_date = date(record.budget_id.date_from.year, int(record.month), 1)
                if from_date < record.budget_id.date_from:
                    from_date = date(record.budget_id.date_from.year + 1, int(record.month), 1)
                to_date = date(record.budget_id.date_from.year, int(record.month),
                               calendar.monthrange(record.budget_id.date_from.year, int(record.month))[1])
                if to_date < from_date:
                    to_date = date(record.budget_id.date_from.year + 1, int(record.month),
                                   calendar.monthrange(record.budget_id.date_from.year + 1, int(record.month))[
                                       1])

                requisition_lines = requisition_sudo.search(
                    [('product_id', '=', record.product_id.id), ('requisition_id.requisition_date', '<=', to_date),
                     ('requisition_id.requisition_date', '>=', from_date), ('requisition_id.state', '=', 'done'),('requisition_id.budget_type','=','capex')])
                if requisition_lines.ids:
                    for reqs in requisition_lines.requisition_id:
                        reqs.capex_budget_id = record.budget_id.id
                    record.requisition_quantity = sum(requisition_lines.mapped('product_uom_qty'))
