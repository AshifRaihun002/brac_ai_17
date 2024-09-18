# -*- coding: utf-8 -*-
# from odoo import http


# class BracProduction(http.Controller):
#     @http.route('/brac_production/brac_production', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_production/brac_production/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_production.listing', {
#             'root': '/brac_production/brac_production',
#             'objects': http.request.env['brac_production.brac_production'].search([]),
#         })

#     @http.route('/brac_production/brac_production/objects/<model("brac_production.brac_production"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_production.object', {
#             'object': obj
#         })

