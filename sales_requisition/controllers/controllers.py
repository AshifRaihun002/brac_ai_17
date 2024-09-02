# -*- coding: utf-8 -*-
# from odoo import http


# class DemandIntent(http.Controller):
#     @http.route('/demand_intent/demand_intent', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/demand_intent/demand_intent/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('demand_intent.listing', {
#             'root': '/demand_intent/demand_intent',
#             'objects': http.request.env['demand_intent.demand_intent'].search([]),
#         })

#     @http.route('/demand_intent/demand_intent/objects/<model("demand_intent.demand_intent"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('demand_intent.object', {
#             'object': obj
#         })

