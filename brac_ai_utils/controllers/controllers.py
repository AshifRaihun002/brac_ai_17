# -*- coding: utf-8 -*-
# from odoo import http


# class BracAiUtils(http.Controller):
#     @http.route('/brac_ai_utils/brac_ai_utils', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_ai_utils/brac_ai_utils/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_ai_utils.listing', {
#             'root': '/brac_ai_utils/brac_ai_utils',
#             'objects': http.request.env['brac_ai_utils.brac_ai_utils'].search([]),
#         })

#     @http.route('/brac_ai_utils/brac_ai_utils/objects/<model("brac_ai_utils.brac_ai_utils"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_ai_utils.object', {
#             'object': obj
#         })

