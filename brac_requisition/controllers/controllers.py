# -*- coding: utf-8 -*-
# from odoo import http


# class BracRequisition(http.Controller):
#     @http.route('/brac_requisition/brac_requisition', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/brac_requisition/brac_requisition/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('brac_requisition.listing', {
#             'root': '/brac_requisition/brac_requisition',
#             'objects': http.request.env['brac_requisition.brac_requisition'].search([]),
#         })

#     @http.route('/brac_requisition/brac_requisition/objects/<model("brac_requisition.brac_requisition"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('brac_requisition.object', {
#             'object': obj
#         })

