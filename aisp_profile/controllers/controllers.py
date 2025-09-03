# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request
import json
from odoo.exceptions import UserError


class AispProfileController(http.Controller):
    def authenticate_token(self):
        try:
            IrHttp = request.env['ir.http'].sudo().__class__
            IrHttp._auth_method_outlook()
        except Exception as e:
            raise UserError(_("Authentication failed: %s") % str(e))

    def _json_response(self, data, status=200):
        return http.Response(
            json.dumps(data),
            status=status,
            content_type='application/json'
        )

    @http.route('/aisp_profile/get', type='http', cors='*', csrf=False, auth='none', methods=['GET'])
    def get_aisp(self, aisp_id=None, **kw):
        # self.authenticate_token()
        aisp_dict_list = []
        if not aisp_id:
            aisps = request.env['res.partner'].sudo().search([('is_aisp', '=', True)])
        else:
            aisps = request.env['res.partner'].sudo().search([('aisp_id', '=', int(aisp_id))])
        for aisp in aisps:
            aisp_dict = {
                'name': aisp.name or '',
                'aisp_id': aisp.aisp_id or '',
                'asc_id': aisp.asc_id.id or 0,
                'asc_code': aisp.asc_code or '',
                'company_type': aisp.company_type or '',
                'aisp_status': aisp.aisp_status or '',
                'nominee_share': aisp.nominee_share or 0,
                'nominee1_share': aisp.nominee1_share or 0,
                'date_of_birth': aisp.date_of_birth.strftime('%Y-%m-%d') if aisp.date_of_birth else "",
                'mobile_number': aisp.mobile or '',
                'phone_number': aisp.phone or '',
                'email': aisp.email or '',

            }
            aisp_dict_list.append(aisp_dict)
        return self._json_response(data=aisp_dict_list)
# 'nominee_name': aisp.nominee_name,
#                 'nominee_relation': aisp.nominee_relation,
#
#
#                 'district_id': aisp.district_id.id,
#                 'zone_id': aisp.zone_id.id,
#                 'region_id': aisp.region_id.id,
#                 'union_id': aisp.union_id.id,
#                 'thana_id': aisp.thana_id.id,
#
#                 'father_name': aisp.father_name,
#                 'mother_name': aisp.mother_name,
#                 'village': aisp.village,
#                 'blood_group': aisp.blood_group,
#                 'nid': aisp.nid,
#                 'nid_attachment': aisp.nid_attachment,
#                 'education': aisp.education,
#                 'govt_training_certificate': aisp.govt_training_certificate,
#                 'whatsapp_number': aisp.whatsapp_number,
#                 'nominee_nid': aisp.nominee_nid,
#                 'nominee1_name': aisp.nominee1_name,
#                 'nominee1_nid': aisp.nominee1_nid,
#                 'nominee1_relation': aisp.nominee1_relation,
#                 'aisp_dls_id': aisp.aisp_dls_id,
#                 'date_of_joining': aisp.date_of_joining,
#                 'date_of_closing_aie': aisp.date_of_closing_aie,
#                 'age': aisp.age,
#                 'date_of_discontinuation': aisp.date_of_discontinuation,
#                 'training_date_from': aisp.training_date_from,
#                 'govt_training_date_from': aisp.govt_training_date_from,
#                 'training_date_to': aisp.training_date_to,
#                 'govt_training_date_to': aisp.govt_training_date_to,
#                 'training_duration': aisp.training_duration,
#                 'govt_training_duration': aisp.govt_training_duration,
#                 'govt_training_institution': aisp.govt_training_institution,
#                 'training_institution': aisp.training_institution,
#                 'internship_date_from': aisp.internship_date_from,
#                 'internship_date_to': aisp.internship_date_to,
#                 'internship_duration': aisp.internship_duration,
#                 'training_completed': aisp.training_completed,
#                 'internship_completed': aisp.internship_completed,
#                 'is_customer': aisp.is_customer,
#                 'is_aisp': aisp.is_aisp,
#                 'total_sales': aisp.total_sales,
#                 'first_sale_date': aisp.first_sale_date,
#                 'last_sale_date': aisp.last_sale_date,
#                 'retirement_date': aisp.retirement_date,
#                 'service_duration': aisp.service_duration,
