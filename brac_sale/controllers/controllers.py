# -*- coding: utf-8 -*-
# from odoo import http


# class BracSale(http.Controller):
#     @http.route('/brac_sale/brac_sale', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_sale/brac_sale/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_sale.listing', {
#             'root': '/brac_sale/brac_sale',
#             'objects': http.request.env['brac_sale.brac_sale'].search([]),
#         })

#     @http.route('/brac_sale/brac_sale/objects/<model("brac_sale.brac_sale"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_sale.object', {
#             'object': obj
#         })

