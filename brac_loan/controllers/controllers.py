# -*- coding: utf-8 -*-
# from odoo import http


# class BracLoan(http.Controller):
#     @http.route('/brac_loan/brac_loan', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_loan/brac_loan/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_loan.listing', {
#             'root': '/brac_loan/brac_loan',
#             'objects': http.request.env['brac_loan.brac_loan'].search([]),
#         })

#     @http.route('/brac_loan/brac_loan/objects/<model("brac_loan.brac_loan"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_loan.object', {
#             'object': obj
#         })

