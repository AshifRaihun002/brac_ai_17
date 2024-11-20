# -*- coding: utf-8 -*-
# from odoo import http


# class DamageReplacement(http.Controller):
#     @http.route('/damage_replacement/damage_replacement', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/damage_replacement/damage_replacement/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('damage_replacement.listing', {
#             'root': '/damage_replacement/damage_replacement',
#             'objects': http.request.env['damage_replacement.damage_replacement'].search([]),
#         })

#     @http.route('/damage_replacement/damage_replacement/objects/<model("damage_replacement.damage_replacement"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('damage_replacement.object', {
#             'object': obj
#         })

