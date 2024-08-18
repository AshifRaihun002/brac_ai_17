# -*- coding: utf-8 -*-
# from odoo import http


# class AdvanceForAisp(http.Controller):
#     @http.route('/advance_for_aisp/advance_for_aisp', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/advance_for_aisp/advance_for_aisp/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('advance_for_aisp.listing', {
#             'root': '/advance_for_aisp/advance_for_aisp',
#             'objects': http.request.env['advance_for_aisp.advance_for_aisp'].search([]),
#         })

#     @http.route('/advance_for_aisp/advance_for_aisp/objects/<model("advance_for_aisp.advance_for_aisp"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('advance_for_aisp.object', {
#             'object': obj
#         })

