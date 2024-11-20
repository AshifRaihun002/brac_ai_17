# -*- coding: utf-8 -*-
# from odoo import http


# class InsurancePremium(http.Controller):
#     @http.route('/insurance_premium/insurance_premium', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/insurance_premium/insurance_premium/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('insurance_premium.listing', {
#             'root': '/insurance_premium/insurance_premium',
#             'objects': http.request.env['insurance_premium.insurance_premium'].search([]),
#         })

#     @http.route('/insurance_premium/insurance_premium/objects/<model("insurance_premium.insurance_premium"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('insurance_premium.object', {
#             'object': obj
#         })

