# -*- coding: utf-8 -*-
# from odoo import http


# class RoadmapConf(http.Controller):
#     @http.route('/roadmap_conf/roadmap_conf', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/roadmap_conf/roadmap_conf/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('roadmap_conf.listing', {
#             'root': '/roadmap_conf/roadmap_conf',
#             'objects': http.request.env['roadmap_conf.roadmap_conf'].search([]),
#         })

#     @http.route('/roadmap_conf/roadmap_conf/objects/<model("roadmap_conf.roadmap_conf"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('roadmap_conf.object', {
#             'object': obj
#         })

