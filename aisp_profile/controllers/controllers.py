# -*- coding: utf-8 -*-
# from odoo import http


# class AispProfile(http.Controller):
#     @http.route('/aisp_profile/aisp_profile', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/aisp_profile/aisp_profile/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('aisp_profile.listing', {
#             'root': '/aisp_profile/aisp_profile',
#             'objects': http.request.env['aisp_profile.aisp_profile'].search([]),
#         })

#     @http.route('/aisp_profile/aisp_profile/objects/<model("aisp_profile.aisp_profile"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('aisp_profile.object', {
#             'object': obj
#         })

