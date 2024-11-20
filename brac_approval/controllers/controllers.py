# -*- coding: utf-8 -*-
# from odoo import http


# class BracApproval(http.Controller):
#     @http.route('/brac_approval/brac_approval', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_approval/brac_approval/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_approval.listing', {
#             'root': '/brac_approval/brac_approval',
#             'objects': http.request.env['brac_approval.brac_approval'].search([]),
#         })

#     @http.route('/brac_approval/brac_approval/objects/<model("brac_approval.brac_approval"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_approval.object', {
#             'object': obj
#         })

