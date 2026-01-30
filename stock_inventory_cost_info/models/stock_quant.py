# Copyright 2019 Tecnativa
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    currency_id = fields.Many2one(
        string='Currency',
        related='company_id.currency_id',
        readonly=True,
        store=False,
    )

    adjustment_cost = fields.Monetary(
        string='Adjustment cost',
        compute='_compute_adjustment_cost',
        store=True,
        currency_field='currency_id',
        help='(Counted Quantity - On Hand Quantity) * Product Cost (standard price).'
    )

    @api.depends('inventory_quantity', 'quantity', 'product_id.standard_price', 'company_id')
    def _compute_adjustment_cost(self):
        for record in self:
            counted = record.inventory_quantity or 0.0
            onhand = record.quantity or 0.0
            diff = counted - onhand
            record.adjustment_cost = diff * (record.product_id.standard_price or 0.0)
