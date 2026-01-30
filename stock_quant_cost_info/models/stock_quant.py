
# -*- coding: utf-8 -*-
from odoo import api, fields, models

class StockQuant(models.Model):
    _inherit = 'stock.quant'

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True,
        readonly=True,
    )

    adjustment_cost = fields.Monetary(
        string='Adjustment cost',
        currency_field='currency_id',
        compute='_compute_adjustment_cost',
        store=False,
        help='(Counted - On Hand) * Unit Cost',
    )

    @api.depends('quantity', 'product_id.standard_price')
    def _compute_adjustment_cost(self):
        for q in self:
            counted = getattr(q, 'inventory_quantity', None)
            if counted is None:
                counted = q.quantity or 0.0
            on_hand = q.quantity or 0.0
            unit_cost = q.product_id.standard_price or 0.0
            q.adjustment_cost = (counted - on_hand) * unit_cost
