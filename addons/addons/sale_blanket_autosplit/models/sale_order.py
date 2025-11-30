from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    blanket_contract_line_id = fields.Many2one(
        "sale.blanket.contract.line",
        string="Blanket Contract Line",
        readonly=True,
        copy=False,
    )


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.model
    def create(self, vals):
        order = super().create(vals)
        # apply logic only on draft / sent
        if order.state in ("draft", "sent"):
            order._apply_blanket_contracts()
        return order

    def write(self, vals):
        res = super().write(vals)
        for order in self:
            # re-apply when lines or partner change while still draft
            if order.state in ("draft", "sent") and (
                "order_line" in vals or "partner_id" in vals
            ):
                order._apply_blanket_contracts()
        return res

    # -------------------------------------------------------------------------
    # Blanket contract lookup
    # -------------------------------------------------------------------------

    def _get_valid_blanket_contracts(self):
        """Return active blanket contracts for this order's customer."""
        self.ensure_one()
        if not self.partner_id:
            return self.env["sale.blanket.contract"]

        today = fields.Date.context_today(self)
        domain = [
            ("partner_id", "=", self.partner_id.id),
            ("state", "=", "active"),
            ("active", "=", True),
            "|",
            ("date_start", "=", False),
            ("date_start", "<=", today),
            "|",
            ("date_end", "=", False),
            ("date_end", ">=", today),
        ]
        return self.env["sale.blanket.contract"].search(domain)

    # -------------------------------------------------------------------------
    # Core logic
    # -------------------------------------------------------------------------

    def _apply_blanket_contracts(self):
        """
        For each order line:
        - allocate quantity to valid blanket contracts (in order)
        - create one line per contract portion with contract price
        - create leftover line with original price (pricelist)
        - remove original line
        """
        for order in self:
            contracts = order._get_valid_blanket_contracts()
            if not contracts:
                continue

            contract_lines = contracts.mapped("line_ids")
            if not contract_lines:
                continue

            # precompute available qty per blanket line
            available_qty = {}
            for cl in contract_lines:
                if not cl.product_id:
                    continue
                # compute remaining quantity based on all other orders
                available = cl.get_available_quantity(order=order)
                if available > 0:
                    available_qty[cl.id] = available

            if not available_qty:
                continue

            # group contract lines by product
            lines_by_product = {}
            for cl in contract_lines:
                avail = available_qty.get(cl.id, 0.0)
                if avail <= 0:
                    continue
                lines_by_product.setdefault(cl.product_id.id, []).append(cl)

            if not lines_by_product:
                continue

            # sort contract lines per product: earliest contract first
            for product_id, cls in lines_by_product.items():
                cls.sort(
                    key=lambda c: (
                        c.contract_id.date_start
                        or fields.Date.from_string("1970-01-01"),
                        c.id,
                    )
                )

            SaleOrderLine = self.env["sale.order.line"]
            new_lines_vals = []
            lines_to_delete = SaleOrderLine

            for line in order.order_line:
                product = line.product_id
                if not product:
                    continue

                product_contract_lines = lines_by_product.get(product.id)
                if not product_contract_lines:
                    # Scenario 4 – product not in any contract
                    continue

                remaining = line.product_uom_qty
                if remaining <= 0:
                    continue

                # original line will be replaced by split lines
                lines_to_delete |= line

                # 1) contract portions
                for cl in product_contract_lines:
                    avail = available_qty.get(cl.id, 0.0)
                    if avail <= 0 or remaining <= 0:
                        continue

                    use_qty = min(remaining, avail)
                    remaining -= use_qty
                    available_qty[cl.id] = avail - use_qty

                    new_lines_vals.append(
                        {
                            "order_id": order.id,
                            "product_id": product.id,
                            "name": line.name,
                            "product_uom_qty": use_qty,
                            "product_uom": line.product_uom.id,
                            "price_unit": cl.price_unit,
                            "discount": line.discount,
                            "tax_id": [(6, 0, line.tax_id.ids)],
                            "blanket_contract_line_id": cl.id,
                        }
                    )

                # 2) leftover – pricelist price
                if remaining > 0:
                    new_lines_vals.append(
                        {
                            "order_id": order.id,
                            "product_id": product.id,
                            "name": line.name,
                            "product_uom_qty": remaining,
                            "product_uom": line.product_uom.id,
                            "price_unit": line.price_unit,  # pricelist value
                            "discount": line.discount,
                            "tax_id": [(6, 0, line.tax_id.ids)],
                        }
                    )

            if lines_to_delete:
                lines_to_delete.unlink()
            if new_lines_vals:
                SaleOrderLine.create(new_lines_vals)