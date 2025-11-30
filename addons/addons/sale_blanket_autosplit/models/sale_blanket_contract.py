from odoo import api, fields, models


class SaleBlanketContract(models.Model):
    _name = "sale.blanket.contract"
    _description = "Sale Blanket Contract"
    _order = "date_start, id"

    name = fields.Char(string="Name", required=True)
    partner_id = fields.Many2one(
        "res.partner",
        string="Customer",
        required=True,
    )
    date_start = fields.Date(string="Start Date")
    date_end = fields.Date(string="End Date")
    active = fields.Boolean(default=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("active", "Active"),
            ("closed", "Closed"),
        ],
        default="draft",
        string="Status",
    )

    line_ids = fields.One2many(
        "sale.blanket.contract.line",
        "contract_id",
        string="Lines",
    )

    def action_activate(self):
        for contract in self:
            contract.state = "active"

    def action_close(self):
        for contract in self:
            contract.state = "closed"


class SaleBlanketContractLine(models.Model):
    _name = "sale.blanket.contract.line"
    _description = "Sale Blanket Contract Line"
    _order = "contract_id, id"

    contract_id = fields.Many2one(
        "sale.blanket.contract",
        string="Contract",
        required=True,
        ondelete="cascade",
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        required=True,
    )
    product_uom = fields.Many2one(
        "uom.uom",
        string="Unit of Measure",
        required=True,
        help="Unit of measure for this contract line.",
    )
    price_unit = fields.Float(
        string="Contract Unit Price",
        required=True,
    )
    qty_original = fields.Float(
        string="Contract Quantity",
        required=True,
        help="Total quantity agreed in this contract line.",
    )

    def get_available_quantity(self, order=None):
        """Return remaining quantity for this contract line,
        excluding quantities already used in other sale orders."""
        self.ensure_one()
        domain = [
            ("blanket_contract_line_id", "=", self.id),
            ("state", "!=", "cancel"),
        ]
        if order:
            domain.append(("order_id", "!=", order.id))
        order_lines = self.env["sale.order.line"].search(domain)
        used_qty = sum(order_lines.mapped("product_uom_qty"))
        available = max(self.qty_original - used_qty, 0.0)
        return available