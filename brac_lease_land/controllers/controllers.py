# -*- coding: utf-8 -*-
# from odoo import http


# class BracLeaseLand(http.Controller):
#     @http.route('/brac_lease_land/brac_lease_land', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_lease_land/brac_lease_land/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_lease_land.listing', {
#             'root': '/brac_lease_land/brac_lease_land',
#             'objects': http.request.env['brac_lease_land.brac_lease_land'].search([]),
#         })

#     @http.route('/brac_lease_land/brac_lease_land/objects/<model("brac_lease_land.brac_lease_land"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_lease_land.object', {
#             'object': obj
#         })

