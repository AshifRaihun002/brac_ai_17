# -*- coding: utf-8 -*-
# from odoo import http


# class BracCapexBudget(http.Controller):
#     @http.route('/brac_capex_budget/brac_capex_budget', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_capex_budget/brac_capex_budget/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_capex_budget.listing', {
#             'root': '/brac_capex_budget/brac_capex_budget',
#             'objects': http.request.env['brac_capex_budget.brac_capex_budget'].search([]),
#         })

#     @http.route('/brac_capex_budget/brac_capex_budget/objects/<model("brac_capex_budget.brac_capex_budget"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_capex_budget.object', {
#             'object': obj
#         })

