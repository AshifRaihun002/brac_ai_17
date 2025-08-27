from odoo import models, fields, api
from datetime import datetime, timedelta


class DistributionReportWizard(models.TransientModel):
    _name = 'distribution.report.wizard'
    _description = 'Distribution Report Wizard'

    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    bull_station_id = fields.Many2one('bull.station', required=True)
    roadmap_ids = fields.Many2many('misl.roadmap', string='Roadmaps')
    # breed_ids = fields.Many2many('animal.breed', string='Breeds')
    product_ids = fields.Many2many('product.product', domain=[('is_eligible_jss', '=', True)], string='Breeds')

    def _get_detailed_report_data(self):
        """ Fetches detailed data for the distribution report based on selected filters """
        report_data = []
        date_from = datetime.combine(self.start_date, datetime.min.time())
        date_to = datetime.combine(self.end_date, datetime.max.time())

        # Step 1: Filter animals based on selected bull station
        animal_profiles = self.env['animal.profile'].sudo().search([
            ('bull_station_id', '=', self.bull_station_id.id)
        ])

        # Step 2: Group animals by roadmap_id and breed_id
        roadmap_grouped_data = {}

        # If roadmap_ids or breed_ids are not selected, group by roadmap and breed for all animals
        if not self.roadmap_ids:
            self.roadmap_ids = self.env['misl.roadmap'].search([])  # Get all roadmaps if none selected
        if not self.breed_ids:
            self.breed_ids = self.env['animal.breed'].search([])  # Get all breeds if none selected
        if not self.product_ids:
            self.product_ids = self.env['product.product'].search(
                [('is_eligible_jss', '=', True)])  # Get all breeds if none selected

        for animal in animal_profiles:
            # Step 2.1: Group by roadmap_id
            for roadmap in self.roadmap_ids:
                if roadmap.id not in roadmap_grouped_data:
                    roadmap_grouped_data[roadmap.id] = {}

                # Step 2.2: Group by breed_id within each roadmap_id
                if animal.breed_id.id not in self.breed_ids.ids:
                    continue  # Skip if breed is not in the selected breed_ids

                breed_data = roadmap_grouped_data[roadmap.id].get(animal.breed_id.id, {
                    "breed_name": animal.breed_id.name,
                    "animals": []
                })

                # Step 2.3: Group by straw_product_id within each breed_id
                # Check if the straw product already exists in the list for this breed
                straw_product_exists = False
                for straw_product_entry in breed_data["animals"]:
                    if straw_product_entry["straw_product_id"] == animal.straw_product_id.id:
                        straw_product_exists = True
                        straw_product_entry["animals"].append({
                            "animal_name": animal.animal_name,
                            "straw_product_id": animal.straw_product_id.id
                        })
                        break

                if not straw_product_exists:
                    # Create a new entry for this straw product if it doesn't exist
                    straw_product_data = {
                        "straw_product_name": animal.straw_product_id.name,
                        "straw_product_id": animal.straw_product_id.id,
                        "animals": [{
                            "animal_name": animal.animal_name,
                            "straw_product_id": animal.straw_product_id.id
                        }]
                    }
                    breed_data["animals"].append(straw_product_data)

                # Update the breed data in roadmap_grouped_data
                roadmap_grouped_data[roadmap.id][animal.breed_id.id] = breed_data

        # Step 3: Loop through grouped data to calculate quantities
        for roadmap_id, breeds in roadmap_grouped_data.items():
            roadmap_data = {
                "roadmap_name": self.env['misl.roadmap'].browse(roadmap_id).name,
                "breeds": []
            }

            for breed_id, breed_data in breeds.items():
                breed_report_data = {
                    "breed_name": breed_data["breed_name"],
                    "straw_products": []
                }

                # Process each straw product for the breed
                for straw_product_data in breed_data["animals"]:
                    straw_product = self.env['product.product'].browse(straw_product_data["straw_product_id"])

                    # Calculate opening stock for the straw product
                    opening_stock = straw_product.with_context(
                        to_date=date_from, warehouse=self.bull_station_id.warehouse_id.id).qty_available
                    stock_location = self.bull_station_id.warehouse_id.lot_stock_id
                    lab_locations = self.env['stock.location'].sudo().search([('is_lab_location', '=', True)])

                    # Calculate received quantities for this straw product
                    received_from_lab = sum(
                        self.env['stock.move.line'].search([
                            ('product_id', '=', straw_product.id),
                            ('date', '>=', self.start_date),
                            ('date', '<=', self.end_date),
                            ('state', '=', 'done'),
                            ('location_dest_id', '=', stock_location.id),
                            ('location_id', 'in', lab_locations.ids)
                        ]).mapped('quantity')
                    )

                    distribution_da = sum(self.env['transfer.distribution.line'].sudo().search([
                        ('product_id', '=', straw_product.id),
                        ('transfer_id.transfer_date', '>=', self.start_date),
                        ('transfer_id.transfer_date', '<=', self.end_date),
                        ('transfer_id.bull_warehouse_id', '=', self.bull_station_id.warehouse_id.id)
                    ]).mapped('demand_quantity'))

                    bull_station_location = self.env['bull.station'].sudo().search([
                        ('warehouse_id', '!=', self.bull_station_id.warehouse_id.id)
                    ]).warehouse_id.lot_stock_id
                    distribution_bbs = sum(
                        self.env['stock.move.line'].search([
                            ('product_id', '=', straw_product.id),
                            ('date', '>=', self.start_date),
                            ('date', '<=', self.end_date),
                            ('state', '=', 'done'),
                            ('location_dest_id', '=', bull_station_location.id),
                            ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)
                        ]).mapped('quantity')
                    )

                    qc_test = 0  # Placeholder for QC testing logic
                    ncp = sum(
                        self.env['stock.move.line'].search([
                            ('product_id', '=', straw_product.id),
                            ('date', '>=', self.start_date),
                            ('date', '<=', self.end_date),
                            ('state', '=', 'done'),
                            ('is_ncp_move', '=', True),
                            ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)
                        ]).mapped('quantity')
                    )

                    # Calculate closing stock for the straw product
                    closing_stock = opening_stock + received_from_lab - distribution_da - distribution_bbs - ncp  # Simplified formula

                    # Add the straw product data to the breed's report
                    breed_report_data["straw_products"].append({
                        "straw_product_name": straw_product_data["straw_product_name"],
                        "opening_stock": opening_stock,
                        "received_from_lab": received_from_lab,
                        "distribution_da": distribution_da,
                        "distribution_bbs": distribution_bbs,
                        "qc_test": qc_test,
                        "ncp": ncp,
                        "closing_stock": closing_stock
                    })

                roadmap_data["breeds"].append(breed_report_data)

            report_data.append(roadmap_data)

        return report_data

    def _get_new_detailed_report_data(self):
        report_data = {}
        date_from = datetime.combine(self.start_date, datetime.min.time())
        date_to = datetime.combine(self.end_date, datetime.max.time())

        # Step 1: Filter animals based on selected bull station
        # animal_profiles = self.env['animal.profile'].sudo().search([('bull_station_id', '=', self.bull_station_id.id)])
        stock_move_obj = self.env['stock.move.line']
        road_maps = self.env['misl.roadmap'].search([])
        product_ids = self.env['product.product'].search([('is_eligible_jss', '=', True), ('tracking', '=', 'lot')])
        if self.roadmap_ids:
            road_maps = self.roadmap_ids
        if self.product_ids:
            product_ids = self.product_ids

        lot_ids = self.env['stock.lot'].search([('product_id', 'in', product_ids.ids),('product_qty', '>', 0)])

        for road_map in road_maps:
            data = {}
            if road_map.name not in report_data:
                report_data[road_map.name] = {}
            for product_id in product_ids:
                op_sum = 0
                rec_lab_sum = 0
                rec_oth_sum = 0
                adj_sum = 0
                da_sum = 0
                dis_oth_sum = 0
                qc_sum = 0
                ncp_sum = 0
                cls_sum = 0
                if product_id.display_name not in report_data[road_map.name]:
                    report_data[road_map.name][product_id.display_name] = {}
                for lot in lot_ids:
                    if lot.product_id.id == product_id.id:
                        if not lot.animal_id.id or lot.animal_id.roadmap_id.id != road_map.id:
                            continue
                        if lot.name not in report_data[road_map.name][
                            product_id.display_name]:
                            report_data[road_map.name][product_id.display_name][lot.name] = {}

                        # for animal_profile in animal_profiles:
                        #     data = {}
                        #     if animal_profile.roadmap_id.name not in report_data:
                        #         report_data[animal_profile.roadmap_id.name] = {}
                        #
                        #     if animal_profile.straw_product_id in product_ids.ids:
                        #         if animal_profile.straw_product_id.display_name not in report_data[animal_profile.roadmap_id.name]:
                        #             report_data[animal_profile.roadmap_id.name][animal_profile.straw_product_id.display_name] = {}
                        #         for lot in lot_ids:
                        #             if lot.product_id.id == animal_profile.straw_product_id.id and lot.name not in report_data[
                        #                 animal_profile.roadmap_id.name][animal_profile.straw_product_id.display_name]:
                        #                 report_data[animal_profile.roadmap_id.name][animal_profile.straw_product_id.display_name][
                        #                     lot.name] = {}

                        # if animal_profile.name not in report_data[animal_profile.roadmap_id.name][
                        #     animal_profile.straw_product_id.name]:
                        #     report_data[animal_profile.roadmap_id.name][animal_profile.straw_product_id.name][
                        #         animal_profile.name] = {}

                        this_lab_location = self.env['stock.location'].sudo().search(
                            [('is_lab_location', '=', True),
                             ('warehouse_id', '=', self.bull_station_id.warehouse_id.id)])
                        other_lab_location = self.env['stock.location'].sudo().search(
                            [('is_lab_location', '=', True),
                             ('warehouse_id', '!=', self.bull_station_id.warehouse_id.id)])
                        this_stock_location = self.bull_station_id.warehouse_id.lot_stock_id
                        other_bull_station = self.env['bull.station'].search(
                            [('warehouse_id', '!=', self.bull_station_id.warehouse_id.id)], limit=1)
                        other_stock_location = other_bull_station.warehouse_id.lot_stock_id
                        da_locations = self.env['stock.location'].sudo().search([('is_da_location', '=', True)])
                        asc_locations = self.env['stock.location'].sudo().search([('is_asc_location', '=', True)])
                        adjustment_locations = self.env['stock.location'].sudo().search([('usage', '=', 'inventory'),
                                                                                         (
                                                                                             'scrap_location', '=',
                                                                                             False)])
                        sql_inbound_outbound = """
                        SELECT
                            SUM(
                              CASE 
                                WHEN location_dest_id = %(stock_loc)s 
                                 AND location_id <> %(stock_loc)s 
                                THEN quantity 
                                ELSE 0 
                              END
                            ) AS inbound_moves,

                            SUM(
                              CASE 
                                WHEN location_id = %(stock_loc)s
                                 AND location_dest_id <> %(stock_loc)s
                                THEN quantity
                                ELSE 0
                              END
                            ) AS outbound_moves

                          FROM stock_move_line
                         WHERE product_id = %(product_id)s
                           AND lot_id = %(lot_id)s
                           AND state = 'done'
                           AND date <= %(date_from)s
                           -- Filter only lines that actually involve this_stock_location 
                           AND (
                                location_id = %(stock_loc)s 
                             OR location_dest_id = %(stock_loc)s
                           )
                        """

                        params_inbound_outbound = {
                            'stock_loc': this_stock_location.id,
                            'product_id': product_id.id,
                            'lot_id': lot.id,
                            'date_from': date_from,
                        }
                        self.env.cr.execute(sql_inbound_outbound, params_inbound_outbound)
                        row = self.env.cr.fetchone()
                        inbound_moves, outbound_moves = row[0] or 0, row[1] or 0
                        opening_stock = inbound_moves - outbound_moves

                        self.env.cr.execute("""
                                    SELECT COALESCE(SUM(quantity), 0)
                                      FROM stock_move_line
                                     WHERE product_id = %s
                                       AND date >= %s
                                       AND date <= %s
                                       AND state = 'done'
                                       AND location_dest_id = %s
                                       AND location_id = %s
                                       AND lot_id = %s
                                """, (
                            product_id.id,
                            date_from,
                            date_to,
                            this_stock_location.id,
                            this_lab_location.id,
                            lot.id
                        ))
                        row = self.env.cr.fetchone()
                        received_from_lab = row[0] if row else 0.0

                        sql_dist_return = """
                        SELECT
                            SUM(
                              CASE WHEN location_id = %(stock_loc)s
                                     AND location_dest_id IN %(da_locs)s
                                   THEN quantity ELSE 0 END
                            ) AS distribution_da,

                            SUM(
                              CASE WHEN location_id = %(stock_loc)s
                                     AND location_dest_id IN %(asc_locs)s
                                   THEN quantity ELSE 0 END
                            ) AS distribution_asc,

                            SUM(
                              CASE WHEN location_id IN %(asc_locs)s
                                     AND location_dest_id = %(stock_loc)s
                                   THEN quantity ELSE 0 END
                            ) AS return_asc,

                            SUM(
                              CASE WHEN location_id IN %(da_locs)s
                                     AND location_dest_id = %(stock_loc)s
                                   THEN quantity ELSE 0 END
                            ) AS return_da

                          FROM stock_move_line
                         WHERE product_id = %(product_id)s
                           AND lot_id = %(lot_id)s
                           AND state = 'done'
                           AND date >= %(date_from)s
                           AND date <= %(date_to)s
                           AND (
                                location_id = %(stock_loc)s
                             OR location_dest_id = %(stock_loc)s
                             OR location_id IN %(da_locs)s
                             OR location_id IN %(asc_locs)s
                             -- Possibly refine to only lines relevant to your distribution flows
                           )
                        """

                        params_dist_return = {
                            'stock_loc': this_stock_location.id,
                            'da_locs': tuple(da_locations.ids),
                            'asc_locs': tuple(asc_locations.ids),
                            'product_id': product_id.id,
                            'lot_id': lot.id,
                            'date_from': date_from,
                            'date_to': date_to,
                        }
                        self.env.cr.execute(sql_dist_return, params_dist_return)
                        dist_row = self.env.cr.fetchone()
                        distribution_da, distribution_asc, return_asc, return_da = dist_row[0] or 0, dist_row[1] or 0, \
                                                                                   dist_row[2] or 0, dist_row[3] or 0
                        total_return = return_asc + return_da
                        total_distribution_to_da_asc = (distribution_da or 0 + distribution_asc or 0) - total_return

                        self.env.cr.execute("""
                                    SELECT COALESCE(SUM(quantity), 0)
                                      FROM stock_move_line
                                     WHERE product_id = %s
                                       AND date >= %s
                                       AND date <= %s
                                       AND state = 'done'
                                       AND location_dest_id = %s
                                       AND location_id = %s
                                       AND lot_id = %s
                                """, (
                            product_id.id,
                            date_from,
                            date_to,
                            other_stock_location.id,
                            this_stock_location.id,
                            lot.id
                        ))
                        row = self.env.cr.fetchone()
                        distributed_to_other = row[0] if row else 0.0

                        query_received = """
                                SELECT COALESCE(SUM(quantity), 0)
                                  FROM stock_move_line
                                 WHERE product_id = %s
                                   AND lot_id = %s
                                   AND date >= %s
                                   AND date <= %s
                                   AND state = 'done'
                                   AND location_dest_id = %s
                                   AND location_id IN %s
                            """

                        # 3) Execute with parameters
                        self.env.cr.execute(query_received, (
                            product_id.id,
                            lot.id,
                            date_from,
                            date_to,
                            this_stock_location.id,
                            (other_stock_location.id, other_lab_location.id)
                        ))
                        row = self.env.cr.fetchone()
                        total_receive_from_other_bull_station = row[0] if row else 0.0

                        query = """
                                SELECT 
                                    COALESCE(
                                      SUM(
                                        CASE 
                                          WHEN (location_id IN %(adj_locs)s 
                                                AND location_dest_id = %(stock_loc)s) 
                                          THEN quantity 
                                          ELSE 0 
                                        END
                                      ), 0
                                    ) AS positive_adjustment_qty,

                                    COALESCE(
                                      SUM(
                                        CASE 
                                          WHEN (location_id = %(stock_loc)s 
                                                AND location_dest_id IN %(adj_locs)s) 
                                          THEN quantity
                                          ELSE 0
                                        END
                                      ), 0
                                    ) AS negative_adjustment_qty

                                  FROM stock_move_line
                                 WHERE product_id = %(product_id)s
                                   AND lot_id = %(lot_id)s
                                   AND date >= %(date_from)s
                                   AND date <= %(date_to)s
                                   AND state = 'done'
                                   AND is_ncp_move = FALSE
                                   -- Only consider lines that match EITHER 'positive' OR 'negative' criteria
                                   AND (
                                        (location_id IN %(adj_locs)s AND location_dest_id = %(stock_loc)s)
                                     OR (location_id = %(stock_loc)s AND location_dest_id IN %(adj_locs)s)
                                   )
                            """

                        params = {
                            'adj_locs': tuple(adjustment_locations.ids),
                            'stock_loc': this_stock_location.id,
                            'product_id': product_id.id,
                            'lot_id': lot.id,
                            'date_from': date_from,
                            'date_to': date_to,
                        }

                        self.env.cr.execute(query, params)
                        row = self.env.cr.fetchone()
                        positive_adjustment_qty, negative_adjustment_qty = row[0] or 0, row[1] or 0
                        total_adjustment_qty = positive_adjustment_qty - negative_adjustment_qty

                        self.env.cr.execute("""
                               SELECT COALESCE(SUM(quantity), 0)
                                 FROM stock_move_line
                                WHERE product_id = %s
                                  AND is_ncp_move = TRUE
                                  AND date >= %s
                                  AND date <= %s
                                  AND state = 'done'
                                  AND location_id = %s
                                  AND lot_id = %s
                           """, (
                            product_id.id,
                            date_from,
                            date_to,
                            this_stock_location.id,
                            lot.id
                        ))
                        row = self.env.cr.fetchone()
                        ncp = row[0] if row else 0.0

                        self.env.cr.execute("""
                                SELECT COALESCE(SUM(post_thaw_total_loss), 0)
                                  FROM quality_check
                                 WHERE qc_type = 'post_thaw_motility'
                                   AND animal_id = %s
                                   AND post_thaw_date >= %s
                                   AND post_thaw_date <= %s
                            """, (
                            lot.animal_id.id,
                            date_from,
                            date_to
                        ))
                        row = self.env.cr.fetchone()
                        qc_check = row[0] if row else 0.0

                        # qc_check = sum(self.env['quality.check'].sudo().search(
                        #     [('qc_type', '=', 'post_thaw_motility'),
                        #      ('animal_id', '=', lot.animal_id.id),
                        #      ('post_thaw_date', '>=', date_from),
                        #      ('post_thaw_date', '<=', date_to)])
                        #                .mapped('post_thaw_total_loss'))

                        # ncp = sum(stock_move_obj.sudo().search([
                        #     ('product_id', '=', product_id.id),
                        #     ('is_ncp_move', '=', True),
                        #     ('date', '>=', date_from),
                        #     ('date', '<=', date_to),
                        #     ('state', '=', 'done'),
                        #     ('location_id', '=', this_stock_location.id),
                        #     ('lot_id', '=', lot.id)
                        # ]).mapped('quantity'))

                        # closing_inbound_moves = sum(
                        #     self.env['stock.move.line'].search([
                        #         ('product_id', '=', animal_profile.straw_product_id.id),
                        #         ('date', '<=', date_to),
                        #         ('lot_id', '=', animal_profile.production_lot_id.id),
                        #         ('state', '=', 'done'),
                        #         ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                        #         ('location_id', '!=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                        #     ]).mapped('quantity')
                        # )
                        #
                        # closing_outbound_moves = sum(
                        #     self.env['stock.move.line'].search([
                        #         ('product_id', '=', animal_profile.straw_product_id.id),
                        #         ('date', '<=', date_to),
                        #         ('lot_id', '=', animal_profile.production_lot_id.id),
                        #         ('state', '=', 'done'),
                        #         ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                        #         ('location_dest_id', '!=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                        #     ]).mapped('quantity')
                        # )
                        #
                        # # Opening stock calculation
                        # closing_stock = closing_inbound_moves - closing_outbound_moves

                        sql_inbound_outbound_closing = """
                                                SELECT
                                                    SUM(
                                                      CASE 
                                                        WHEN location_dest_id = %(stock_loc)s 
                                                         AND location_id <> %(stock_loc)s 
                                                        THEN quantity 
                                                        ELSE 0 
                                                      END
                                                    ) AS inbound_moves,

                                                    SUM(
                                                      CASE 
                                                        WHEN location_id = %(stock_loc)s
                                                         AND location_dest_id <> %(stock_loc)s
                                                        THEN quantity
                                                        ELSE 0
                                                      END
                                                    ) AS outbound_moves

                                                  FROM stock_move_line
                                                 WHERE product_id = %(product_id)s
                                                   AND lot_id = %(lot_id)s
                                                   AND state = 'done'
                                                   AND date <= %(date_to)s
                                                   -- Filter only lines that actually involve this_stock_location 
                                                   AND (
                                                        location_id = %(stock_loc)s 
                                                     OR location_dest_id = %(stock_loc)s
                                                   )
                                                """

                        params_inbound_outbound_closing = {
                            'stock_loc': this_stock_location.id,
                            'product_id': product_id.id,
                            'lot_id': lot.id,
                            'date_to': date_to,
                        }
                        self.env.cr.execute(sql_inbound_outbound_closing, params_inbound_outbound_closing)
                        row = self.env.cr.fetchone()
                        inbound_moves, outbound_moves = row[0] or 0, row[1] or 0
                        closing = inbound_moves - outbound_moves

                        # closing = (
                        #         opening_stock + received_from_lab + total_receive_from_other_bull_station + total_adjustment_qty -
                        #         total_distribution_to_da_asc - distributed_to_other - qc_check - ncp)

                        data['roadmap'] = road_map.name
                        data['breed_name'] = product_id.display_name
                        data['bull_name'] = lot.name
                        data['opening_stock'] = opening_stock
                        op_sum += opening_stock
                        data['received_from_lab'] = received_from_lab
                        rec_lab_sum += received_from_lab
                        data['receive_from_other_bull_station'] = total_receive_from_other_bull_station
                        rec_oth_sum += total_receive_from_other_bull_station
                        data['total_adjustment'] = total_adjustment_qty
                        adj_sum += total_adjustment_qty
                        data['distribute_to_da'] = total_distribution_to_da_asc
                        da_sum += total_distribution_to_da_asc
                        data['distribute_to_other'] = distributed_to_other
                        dis_oth_sum += distributed_to_other
                        data['qc_check'] = qc_check
                        qc_sum += qc_check
                        data['ncp'] = ncp
                        ncp_sum += ncp
                        data['closing_stock'] = closing
                        cls_sum += closing
                        report_data[road_map.name][product_id.display_name][lot.name].update(data)
                sum_data = {}
                sum_data['roadmap'] = road_map.name
                sum_data['breed_name'] = product_id.display_name
                sum_data['bull_name'] = 'Total'
                sum_data['opening_stock'] = op_sum
                sum_data['received_from_lab'] = rec_lab_sum
                sum_data['receive_from_other_bull_station'] = rec_oth_sum
                sum_data['total_adjustment'] = adj_sum
                sum_data['distribute_to_da'] = da_sum
                sum_data['distribute_to_other'] = dis_oth_sum
                sum_data['qc_check'] = qc_sum
                sum_data['ncp'] = ncp_sum
                sum_data['closing_stock'] = cls_sum
                report_data[road_map.name][product_id.display_name]['Total'] = sum_data
        return report_data

    def fetch_data(self):
        report = self._get_new_detailed_report_data()
        print("report", report)
        return report

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("sales_requisition.action_semen_distribution_report")
        report_data = self._get_new_detailed_report_data()

        return report.report_action(self, data={'report_data': report_data})

    def print_pdf(self):
        report = self.env.ref("sales_requisition.action_semen_distribution_report")
        report_data = self._get_new_detailed_report_data()

        return report.report_action(self, data={'report_data': report_data})

    # make roadmap wise excel report
    def download_semen_dist_excel_action(self):
        report = self.env.ref("sales_requisition.distribution_wizard_repo_xlxs_action")
        data = self._get_new_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
