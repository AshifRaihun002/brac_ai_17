# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request, Response
import json


class RoadmapApiController(http.Controller):
    """
    API Controller for Roadmap Configuration models.
    """

    def _json_response(self, data, status=200):
        """Helper to create a JSON response."""
        return Response(
            json.dumps(data, default=str),
            content_type='application/json',
            status=status
        )

    # District endpoints
    @http.route('/api/districts', auth='public', type='http', methods=['GET'], csrf=False)
    def get_districts(self, **kw):
        """
        Get all districts.
        Returns a JSON array of district objects.
        """
        try:
            districts = request.env['misl.district'].search_read(
                [],
                fields=['id', 'name', 'region_id', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
            )
            return self._json_response(districts)
        except Exception as e:
            return self._json_response({'error': str(e)}, status=500)

    @http.route('/api/districts/<int:rec_id>', auth='public', type='http', methods=['GET'], csrf=False)
    def get_district(self, rec_id, **kw):
        """
        Get a single district by its ID.
        Returns a JSON object of the district.
        """
        try:
            district = request.env['misl.district'].search_read(
                [('id', '=', rec_id)],
                fields=['id', 'name', 'region_id', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
            )
            if not district:
                return self._json_response({'error': 'District not found'}, status=404)
            return self._json_response(district[0])
        except Exception as e:
            return self._json_response({'error': str(e)}, status=500)


@http.route('/api/regions', auth='public', type='http', methods=['GET'], csrf=False)
def get_regions(self, **kw):
    """
    Get all regions.
    Returns a JSON array of region objects.
    """
    try:
        regions = request.env['misl.region'].search_read(
            [],
            fields=['id', 'name', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
        )
        return self._json_response(regions)
    except Exception as e:
        return self._json_response({'error': str(e)}, status=500)


@http.route('/api/regions/<int:rec_id>', auth='public', type='http', methods=['GET'], csrf=False)
def get_region(self, rec_id, **kw):
    """
    Get a single region by its ID.
    Returns a JSON object of the region.
    """
    try:
        region = request.env['misl.region'].search_read(
            [('id', '=', rec_id)],
            fields=['id', 'name', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
        )
        if not region:
            return self._json_response({'error': 'Region not found'}, status=404)
        return self._json_response(region[0])
    except Exception as e:
        return self._json_response({'error': str(e)}, status=500)


@http.route('/api/thanas', auth='public', type='http', methods=['GET'], csrf=False)
def get_thanas(self, **kw):
    """
    Get all thanas (upazilas).
    Returns a JSON array of thana objects.
    """
    try:
        thanas = request.env['misl.thana'].search_read(
            [],
            fields=['id', 'name', 'district_id', 'region_id', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
        )
        return self._json_response(thanas)
    except Exception as e:
        return self._json_response({'error': str(e)}, status=500)


@http.route('/api/thanas/<int:rec_id>', auth='public', type='http', methods=['GET'], csrf=False)
def get_thana(self, rec_id, **kw):
    """
    Get a single thana by its ID.
    Returns a JSON object of the thana.
    """
    try:
        thana = request.env['misl.thana'].search_read(
            [('id', '=', rec_id)],
            fields=['id', 'name', 'district_id', 'region_id', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
        )
        if not thana:
            return self._json_response({'error': 'Thana not found'}, status=404)
        return self._json_response(thana[0])
    except Exception as e:
        return self._json_response({'error': str(e)}, status=500)


@http.route('/api/unions', auth='public', type='http', methods=['GET'], csrf=False)
def get_unions(self, **kw):
    """
   Get all unions.
   Returns a JSON array of union objects.
   """
    try:
        unions = request.env['misl.union'].search_read(
            [],
            fields=['id', 'name', 'thana_id', 'district_id', 'region_id', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
        )
        return self._json_response(unions)
    except Exception as e:
        return self._json_response({'error': str(e)}, status=500)


@http.route('/api/unions/<int:rec_id>', auth='public', type='http', methods=['GET'], csrf=False)
def get_union(self, rec_id, **kw):
    """
    Get a single union by its ID.
    Returns a JSON object of the union.
    """
    try:
        union = request.env['misl.union'].search_read(
            [('id', '=', rec_id)],
            fields=['id', 'name', 'thana_id', 'district_id', 'region_id', 'rsm_id', 'roadmap_id', 'zone_id', 'zsm_id']
        )
        if not union:
            return self._json_response({'error': 'Union not found'}, status=404)
        return self._json_response(union[0])
    except Exception as e:
        return self._json_response({'error': str(e)}, status=500)