# -*- coding: utf-8 -*-
# from odoo import http


# class BracAnimalProfile(http.Controller):
#     @http.route('/brac_animal_profile/brac_animal_profile', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_animal_profile/brac_animal_profile/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_animal_profile.listing', {
#             'root': '/brac_animal_profile/brac_animal_profile',
#             'objects': http.request.env['brac_animal_profile.brac_animal_profile'].search([]),
#         })

#     @http.route('/brac_animal_profile/brac_animal_profile/objects/<model("brac_animal_profile.brac_animal_profile"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_animal_profile.object', {
#             'object': obj
#         })

