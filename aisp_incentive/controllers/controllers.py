# -*- coding: utf-8 -*-
# from odoo import http


# class AispIncentive(http.Controller):
#     @http.route('/aisp_incentive/aisp_incentive', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/aisp_incentive/aisp_incentive/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('aisp_incentive.listing', {
#             'root': '/aisp_incentive/aisp_incentive',
#             'objects': http.request.env['aisp_incentive.aisp_incentive'].search([]),
#         })

#     @http.route('/aisp_incentive/aisp_incentive/objects/<model("aisp_incentive.aisp_incentive"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('aisp_incentive.object', {
#             'object': obj
#         })

