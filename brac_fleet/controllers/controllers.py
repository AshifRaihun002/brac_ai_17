# -*- coding: utf-8 -*-
# from odoo import http


# class BracFleet(http.Controller):
#     @http.route('/brac_fleet/brac_fleet', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_fleet/brac_fleet/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_fleet.listing', {
#             'root': '/brac_fleet/brac_fleet',
#             'objects': http.request.env['brac_fleet.brac_fleet'].search([]),
#         })

#     @http.route('/brac_fleet/brac_fleet/objects/<model("brac_fleet.brac_fleet"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_fleet.object', {
#             'object': obj
#         })

