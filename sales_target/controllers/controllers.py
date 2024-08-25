# -*- coding: utf-8 -*-
# from odoo import http


# class SalesTarget(http.Controller):
#     @http.route('/sales_target/sales_target', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/sales_target/sales_target/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('sales_target.listing', {
#             'root': '/sales_target/sales_target',
#             'objects': http.request.env['sales_target.sales_target'].search([]),
#         })

#     @http.route('/sales_target/sales_target/objects/<model("sales_target.sales_target"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('sales_target.object', {
#             'object': obj
#         })

