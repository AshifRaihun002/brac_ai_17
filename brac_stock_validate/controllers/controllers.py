# -*- coding: utf-8 -*-
# from odoo import http


# class BracStockValidate(http.Controller):
#     @http.route('/brac_stock_validate/brac_stock_validate', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_stock_validate/brac_stock_validate/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_stock_validate.listing', {
#             'root': '/brac_stock_validate/brac_stock_validate',
#             'objects': http.request.env['brac_stock_validate.brac_stock_validate'].search([]),
#         })

#     @http.route('/brac_stock_validate/brac_stock_validate/objects/<model("brac_stock_validate.brac_stock_validate"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_stock_validate.object', {
#             'object': obj
#         })

