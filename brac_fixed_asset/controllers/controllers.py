# -*- coding: utf-8 -*-
# from odoo import http


# class BracFixedAsset(http.Controller):
#     @http.route('/brac_fixed_asset/brac_fixed_asset', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_fixed_asset/brac_fixed_asset/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_fixed_asset.listing', {
#             'root': '/brac_fixed_asset/brac_fixed_asset',
#             'objects': http.request.env['brac_fixed_asset.brac_fixed_asset'].search([]),
#         })

#     @http.route('/brac_fixed_asset/brac_fixed_asset/objects/<model("brac_fixed_asset.brac_fixed_asset"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_fixed_asset.object', {
#             'object': obj
#         })

