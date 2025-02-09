from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from collections import defaultdict
from datetime import datetime, timedelta


class EvaporationLossReportWizard(models.TransientModel):
    _name = "evaporation.loss.report.wizard"

    from_date = fields.Date("From Date", required=True)
    to_date = fields.Date("To Date", required=True)
    asc_ids = fields.Many2many("misl.area.sales.center", string="Area Sales Center")
    warehouse_ids = fields.Many2many("stock.warehouse", string="Warehouse")
    # roadmap_ids = fields.Many2many("misl.roadmap", string="Roadmap")
    is_monthly = fields.Boolean("Is Monthly", default=False)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        readonly=True,
        tracking=True,
        default=lambda self: self.env.company,
    )

    # report_type = fields.Selection(
    #     [("supply_chain", "Supply Chain"), ("sales", "Sales"), ("vie", "VIE")],
    #     default="supply_chain",
    #     string="Report Type",
    #     required=True,
    # )

    @api.constrains
    def _check_to_date(self):
        for rec in self:
            if rec.to_date < rec.from_date:
                raise UserError("To Date should be greater than From Date")

    def _get_months_in_range(self, start_date, end_date):
        """Get the months between the start_date and end_date."""
        months = {}
        current_date = start_date.replace(day=1)
        while current_date <= end_date:
            month_name = current_date.strftime(
                "%B"
            ).lower()  # Get full month name in lowercase
            next_month = (current_date.month % 12) + 1
            year = (
                current_date.year if current_date.month != 12 else current_date.year + 1
            )
            start_of_next_month = datetime(year, next_month, 1).date()
            months[month_name] = (
                current_date,
                min(end_date, start_of_next_month - timedelta(days=1)),
            )
            current_date = start_of_next_month
        return months

    @api.onchange("from_date", "to_date")
    def _onchange_date(self):
        if self.from_date and self.to_date:
            if self.from_date > self.to_date:
                raise ValidationError(
                    "To date must be greater than or equal to from date."
                )

    def action_fetch_data(self):
        """Get opening stock of each warehouse for selected products."""
        product_ids = self.env["product.product"].search(
            [("is_ln2_product", "=", True)]
        )
        result = {}
        months = self._get_months_in_range(self.from_date, self.to_date)
        if not self.warehouse_ids:
            raise ValidationError("Please select warehouse.")
        for warehouse in self.warehouse_ids:
            # Get opening stock of each warehouse
            warehouse_opening_stock = 0
            received_ln2 = 0
            for product in product_ids:
                opening_stock = product.with_context(
                    from_date=self.from_date, warehouse=warehouse.id
                ).qty_available
                warehouse_opening_stock += opening_stock

            # Get distribution of each warehouse
            dist_sudo = self.env["transfer.distribution"].sudo()
            ev_sudo = self.env["evaporation.loss"].sudo()
            if self.is_monthly:
                for month_name, (start_date, end_date) in months.items():
                    if not month_name in result:
                        result[month_name] = {}
                    if not warehouse.name in result[month_name]:
                        result[month_name][warehouse.name] = {}
                    stock_move_lines = self.env["stock.move.line"].search(
                        [
                            ("product_id.is_ln2_product", "=", True),
                            ("state", "=", "done"),
                            ("date", ">=", start_date),
                            ("date", "<=", end_date),
                            ("picking_id.picking_type_id.code", "=", "incoming"),
                            (
                                "picking_id.location_dest_id.warehouse_id",
                                "=",
                                warehouse.id,
                            ),
                        ]
                    )
                    for line in stock_move_lines:
                        received_ln2 += line.quantity
                    result[month_name][warehouse.name] = {
                        "opening_stock": warehouse_opening_stock,
                        "received_ln2": received_ln2,
                        "total": warehouse_opening_stock + received_ln2,
                    }
                    domain = [
                        ("bull_warehouse_id", "=", warehouse.id),
                        ("transfer_date", ">=", self.from_date),
                        ("transfer_date", "<=", self.to_date),
                    ]
                    to_da = dist_sudo.search(
                        domain + [("ln2_distribution_type", "=", "to_da")]
                    )
                    to_da_ln2 = sum(
                        to_da.mapped("distribution_line_ids")
                        .filtered(lambda x: x.product_id.is_ln2_product)
                        .mapped("transfer_quantity")
                    )
                    to_asc = dist_sudo.search(
                        domain + [("ln2_distribution_type", "=", "to_asc")]
                    )
                    to_asc_ln2 = sum(
                        to_asc.mapped("distribution_line_ids")
                        .filtered(lambda x: x.product_id.is_ln2_product)
                        .mapped("transfer_quantity")
                    )
                    result[month_name][warehouse.name] = {
                        "Distribution_Bull-station": to_da_ln2,
                        "Distribution_ASC": to_asc_ln2,
                        "Distribution_Total": to_asc_ln2,
                    }
                    ev_domain = [
                        ("date", ">=", self.from_date),
                        ("date", "<=", self.to_date),
                        ("location_id", "=", warehouse.lot_stock_id.id),
                    ]
                    ev_loss = ev_sudo.search(ev_domain)
                    balance = sum(ev_loss.mapped("quantity"))
                    result[month_name][warehouse.name]["Balance"] = balance
                    ep_loss = (
                            warehouse_opening_stock
                            + received_ln2
                            - (to_da_ln2 + to_asc_ln2)
                            - balance
                    )
                    result[month_name][warehouse.name]["Evaporation_Loss"] = ep_loss
                    result[month_name][warehouse.name][
                        "Evaporation_Loss_percentage"
                    ] = (
                        ep_loss
                        * 100
                        / ((warehouse_opening_stock + received_ln2) - balance)
                        if ((warehouse_opening_stock + received_ln2) - balance) > 0
                        else 0
                    )
            else:
                stock_move_lines = self.env["stock.move.line"].search(
                    [
                        ("product_id.is_ln2_product", "=", True),
                        ("state", "=", "done"),
                        ("date", ">=", self.from_date),
                        ("date", "<=", self.to_date),
                        ("picking_id.picking_type_id.code", "=", "incoming"),
                        ("picking_id.location_dest_id.warehouse_id", "=", warehouse.id),
                    ]
                )
                for line in stock_move_lines:
                    received_ln2 += line.quantity
                result[warehouse.name] = {
                    "opening_stock": warehouse_opening_stock,
                    "received_ln2": received_ln2,
                    "total": warehouse_opening_stock + received_ln2,
                }

                domain = [
                    ("bull_warehouse_id", "=", warehouse.id),
                    ("transfer_date", ">=", self.from_date),
                    ("transfer_date", "<=", self.to_date),
                ]
                to_da = dist_sudo.search(
                    domain + [("ln2_distribution_type", "=", "to_da")]
                )
                to_da_ln2 = sum(
                    to_da.mapped("distribution_line_ids")
                    .filtered(lambda x: x.product_id.is_ln2_product)
                    .mapped("transfer_quantity")
                )
                to_asc = dist_sudo.search(
                    domain + [("ln2_distribution_type", "=", "to_asc")]
                )
                to_asc_ln2 = sum(
                    to_asc.mapped("distribution_line_ids")
                    .filtered(lambda x: x.product_id.is_ln2_product)
                    .mapped("transfer_quantity")
                )
                result[warehouse.name]["Distribution_Bull-station"] = to_da_ln2
                result[warehouse.name]["Distribution_ASC"] = to_asc_ln2
                result[warehouse.name]["Distribution_Total"] = to_da_ln2 + to_asc_ln2

                ev_domain = [
                    ("date", ">=", self.from_date),
                    ("date", "<=", self.to_date),
                    ("location_id", "=", warehouse.lot_stock_id.id),
                ]
                ev_loss = ev_sudo.search(ev_domain)
                balance = sum(ev_loss.mapped("quantity"))
                result[warehouse.name]["Balance"] = balance
                ep_loss = (
                        warehouse_opening_stock
                        + received_ln2
                        - (to_da_ln2 + to_asc_ln2)
                        - balance
                )
                result[warehouse.name]["Evaporation_Loss"] = ep_loss
                result[warehouse.name]["Evaporation_Loss_percentage"] = (
                    ep_loss * 100 / ((warehouse_opening_stock + received_ln2) - balance)
                    if ((warehouse_opening_stock + received_ln2) - balance) > 0
                    else 0
                )
        return {"data": result}

    def action_new_fetch_data(self):
        product_ids = self.env["product.product"].search(
            [("is_ln2_product", "=", True)]
        )
        result = {}
        if not self.asc_ids:
            raise ValidationError("Please select Area Sales Center.")
        for asc_id in self.asc_ids:
            # Get opening stock of each warehouse
            warehouse_opening_stock = 0
            received_ln2 = 0
            for product in product_ids:
                opening_stock = product.with_context(
                    to_date=self.from_date, warehouse=asc_id.warehouse_id.id
                ).qty_available
                warehouse_opening_stock += opening_stock

            ev_sudo = self.env["evaporation.loss"].sudo()
            dist_sudo = self.env["transfer.distribution"].sudo()
            consumption_sudo = self.env["material.consumption"].sudo()
            to_asc_ln2 = self.env["stock.move.line"].search(
                [
                    ("product_id.is_ln2_product", "=", True),
                    ("state", "=", "done"),
                    ("date", ">=", self.from_date),
                    ("date", "<=", self.to_date),
                    ("location_dest_id.warehouse_id", "=", asc_id.warehouse_id.id),
                ]
            )
            from_asc_delivery = self.env["stock.move.line"].search(
                [
                    ("product_id.is_ln2_product", "=", True),
                    ("state", "=", "done"),
                    ("date", ">=", self.from_date),
                    ("date", "<=", self.to_date),
                    ("picking_id.picking_type_id.code", "=", "outgoing"),
                    ("location_id.warehouse_id", "=", asc_id.warehouse_id.id),
                ]
            )
            delivery_qty = sum(from_asc_delivery.mapped('quantity'))
            received_ln2 = sum(to_asc_ln2.mapped('quantity'))
            result[asc_id.name] = {
                "opening_stock": warehouse_opening_stock,
                "total_received": received_ln2,
                "total": warehouse_opening_stock + received_ln2,
            }
            domain = [
                ("type", "=", "asc"),
                ("date", ">=", self.from_date),
                ("date", "<=", self.to_date),
                ("asc_warehouse_id", "=", asc_id.warehouse_id.id),
            ]
            ev_loss = ev_sudo.search(domain)
            balance = sum(ev_loss.mapped("evaporation_loss"))
            consume = sum(ev_loss.mapped("consumption_qty"))

            result[asc_id.name]["Consume"] = consume
            consumption_domain = [
                ("date", ">=", self.from_date),
                ("date", "<=", self.to_date),
                ("warehouse_id", "=", asc_id.warehouse_id.id),
            ]
            consumptions = consumption_sudo.search(consumption_domain)
            total_consumption = 0
            for consumption in consumptions:
                for line in consumption.line_ids:
                    if line.product_id.is_ln2_product:
                        total_consumption += line.quantity
            result[asc_id.name]["total_consumption"] = total_consumption
            result[asc_id.name]["delivery"] = delivery_qty
            ep_loss = balance
            result[asc_id.name]["total_loss"] = ep_loss
            result[asc_id.name][
                "Balance"] = warehouse_opening_stock + received_ln2 - delivery_qty - total_consumption - ep_loss

            result[asc_id.name]["loss_percentage"] = (
                ep_loss * 100 / (warehouse_opening_stock + received_ln2) if (
                                                                                        warehouse_opening_stock + received_ln2) > 0 else 0
                if (warehouse_opening_stock + received_ln2) > 0
                else 0
            )

        return {"data": result}

        # elif self.report_type == "supply_chain":
        #     if not self.warehouse_ids:
        #         raise ValidationError("Please select Warehouse.")
        #     for warehouse in self.warehouse_ids:
        #         # Get opening stock of each warehouse
        #         warehouse_opening_stock = 0
        #         for product in product_ids:
        #             opening_stock = product.with_context(
        #                 to_date=self.from_date, warehouse=warehouse.id
        #             ).qty_available
        #             warehouse_opening_stock += opening_stock
        #
        #         dist_sudo = self.env["transfer.distribution"].sudo()
        #         to_da = dist_sudo.search(
        #             [("ln2_distribution_type", "=", "to_da"), ("transfer_date", ">=", self.from_date),
        #              ("transfer_date", "<=", self.to_date), ("bull_warehouse_id", "=", warehouse.id)]
        #         )
        #
        #         for dist in to_da:
        #             for line in dist.distribution_line_ids:
        #                 if not line.asc_id.name in result:
        #                     result[line.asc_id.name] = {}
        #                     result[line.asc_id.name]["Distribution"] = 0
        #                     to_asc = dist_sudo.search(
        #                         [("ln2_distribution_type", "=", "to_asc"), ("bull_warehouse_id", "=", warehouse.id),
        #                          ("transfer_date", ">=", self.from_date),
        #                          ("transfer_date", "<=", self.to_date), ("asc_id", "=", line.asc_id.id)]
        #                     )
        #                     result[line.asc_id.name]["Received"] = sum(
        #                         to_asc.mapped("distribution_line_ids")
        #                         .filtered(lambda x: x.product_id.is_ln2_product)
        #                         .mapped("received_quantity")
        #                     )
        #
        #                 result[line.asc_id.name]["Distribution"] += line.demand_quantity
        #
        #     for key, value in result.items():
        #         value["Loss"] = value["Distribution"] - value["Received"]
        #         value["Loss(%)"] = (value["Distribution"] - value["Received"]) * 100 / value["Distribution"] if value["Distribution"] > 0 else 0
        #
        #     return {"data": result}
        # elif self.report_type == "vie":
        #     result = []
        #     if not self.warehouse_ids:
        #         raise ValidationError("Please select Warehouse.")
        #     lab_locations = self.env['stock.location'].sudo().search(
        #         [('is_lab_location', '=', True)])
        #     for warehouse in self.warehouse_ids:
        #         # Get opening stock of each warehouse
        #         data={}
        #         warehouse_opening_stock = 0
        #         stock_move_obj = self.env['stock.move.line']
        #         received_qty = 0
        #         lab_distributed = 0
        #         asc_distributed = 0
        #         warehouse_closing_stock = 0
        #         for product in product_ids:
        #             opening_stock = product.with_context(
        #                 to_date=self.from_date, warehouse=warehouse.id
        #             ).qty_available
        #             warehouse_opening_stock += opening_stock
        #             closing_stock = product.with_context(
        #                 to_date=self.to_date, warehouse=warehouse.id
        #             ).qty_available
        #             warehouse_closing_stock += closing_stock
        #             received_in = sum(
        #                 stock_move_obj.search([
        #                     ('product_id', '=', product.id),
        #                     ('date', '>=', self.from_date),
        #                     ('date', '<=', self.to_date),
        #                     ('state', '=', 'done'),
        #                     ('location_dest_id', '=', warehouse.lot_stock_id.id)
        #                 ]).mapped('quantity')
        #             )
        #             received_qty += received_in
        #             distribution_asc = sum(self.env['transfer.distribution.line'].sudo().search([
        #                 ('product_id', '=', product.id),
        #                 ('transfer_id.transfer_date', '>=', self.from_date),
        #                 ('transfer_id.transfer_date', '<=', self.to_date),
        #                 # ('transfer_id.semen_distribution_type', '==', 'to_da'),
        #                 ('transfer_id.semen_distribution_type', '=', 'to_da'),
        #                 ('transfer_id.bull_warehouse_id', '=', warehouse.id)
        #             ]).mapped('demand_quantity'))
        #             asc_distributed += distribution_asc
        #             distributed_to_labs = sum(
        #                 stock_move_obj.search([
        #                     ('product_id', '=', product.id),
        #                     ('date', '>=', self.from_date),
        #                     ('date', '<=', self.to_date),
        #                     ('state', '=', 'done'),
        #                     ('location_dest_id', 'in', lab_locations.ids),
        #                     ('location_id', '=', warehouse.lot_stock_id.id)
        #                 ]).mapped('quantity')
        #             )
        #             lab_distributed += distributed_to_labs
        #         loss=warehouse_opening_stock + received_qty - lab_distributed - asc_distributed
        #         data['location_name'] = warehouse.lot_stock_id.name
        #         data['opening_balance'] = warehouse_opening_stock
        #         data['received'] = received_qty
        #         data['lab_distributed'] = lab_distributed
        #         data['asc_distributed'] = asc_distributed
        #         data['closing_balance'] = warehouse_closing_stock
        #         data['ev_loss'] = loss
        #         data['loss(%)'] = loss*100/(warehouse_opening_stock+received_qty) if (warehouse_opening_stock+received_qty) > 0 else 0
        #         result.append(data)
        #     return {"data": result}

    def action_preview_el_report(self, report_type: str = "qweb-html"):
        # if self.report_type == "sales":
        report = self.env.ref(
            "sales_requisition.action_report_brac_evaporation_loss_wizard"
        )
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref(
            "sales_requisition.action_report_brac_evaporation_loss_wizard"
        )
        report.sudo().write({"report_type": "qweb-pdf"})

        el_data = self.action_new_fetch_data()
        # return report.report_action(self, data=el_data)
        return report.report_action(self)

    def download_el_excel(self):
        report = self.env.ref("sales_requisition.brac_evaporation_loss_excel_action")
        data = self.action_new_fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
