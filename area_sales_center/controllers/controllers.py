# -*- coding: utf-8 -*-
# from odoo import http


# class AreaSalesCenter(http.Controller):
#     @http.route('/area_sales_center/area_sales_center', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/area_sales_center/area_sales_center/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('area_sales_center.listing', {
#             'root': '/area_sales_center/area_sales_center',
#             'objects': http.request.env['area_sales_center.area_sales_center'].search([]),
#         })

#     @http.route('/area_sales_center/area_sales_center/objects/<model("area_sales_center.area_sales_center"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('area_sales_center.object', {
#             'object': obj
#         })

