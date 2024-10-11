# -*- coding: utf-8 -*-
# from odoo import http


# class BracAccountBudget(http.Controller):
#     @http.route('/brac_account_budget/brac_account_budget', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_account_budget/brac_account_budget/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_account_budget.listing', {
#             'root': '/brac_account_budget/brac_account_budget',
#             'objects': http.request.env['brac_account_budget.brac_account_budget'].search([]),
#         })

#     @http.route('/brac_account_budget/brac_account_budget/objects/<model("brac_account_budget.brac_account_budget"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_account_budget.object', {
#             'object': obj
#         })

