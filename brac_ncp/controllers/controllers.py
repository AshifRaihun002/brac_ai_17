# -*- coding: utf-8 -*-
# from odoo import http


# class BracNcp(http.Controller):
#     @http.route('/brac_ncp/brac_ncp', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_ncp/brac_ncp/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_ncp.listing', {
#             'root': '/brac_ncp/brac_ncp',
#             'objects': http.request.env['brac_ncp.brac_ncp'].search([]),
#         })

#     @http.route('/brac_ncp/brac_ncp/objects/<model("brac_ncp.brac_ncp"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_ncp.object', {
#             'object': obj
#         })

