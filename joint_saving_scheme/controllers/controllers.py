# -*- coding: utf-8 -*-
# from odoo import http


# class JointSavingScheme(http.Controller):
#     @http.route('/joint_saving_scheme/joint_saving_scheme', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/joint_saving_scheme/joint_saving_scheme/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('joint_saving_scheme.listing', {
#             'root': '/joint_saving_scheme/joint_saving_scheme',
#             'objects': http.request.env['joint_saving_scheme.joint_saving_scheme'].search([]),
#         })

#     @http.route('/joint_saving_scheme/joint_saving_scheme/objects/<model("joint_saving_scheme.joint_saving_scheme"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('joint_saving_scheme.object', {
#             'object': obj
#         })

