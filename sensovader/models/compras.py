# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SensovaderPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    venta = fields.Many2one('sale.order', string='Venta', copy=False)
    is_machine = fields.Boolean(string='Es una máquina', compute='_compute_has_machine', store=True)
    sale_ids = fields.Many2many('sale.order', 'sale_purchase_order_rel', 'purchase_id', 'sale_id', 'Ventas')

    partner_id = fields.Many2one(compute='_compute_partner_by_equivalent_product', store=True, readonly=False)

    @api.depends('order_line.product_id')
    def _compute_has_machine(self):
        for order in self:
            order.is_machine = bool(order.order_line.mapped('product_id').filtered(lambda p: getattr(p, 'is_machine', False)))

    def create_sale_order(self):
        for po in self:
            sale = self.env['sale.order'].create({
                'partner_id': po.company_id.partner_id.id,
                'compra': po.id,
                'date_order': po.date_order,
                'order_line': [
                    (0, 0, {
                        'name': line.name,
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.product_qty,
                        'price_unit': line.price_unit,
                        'product_uom': line.product_uom.id,
                        'discount': getattr(line, 'discount', 0.0) or 0.0,
                        'machine_id': self.env['machine.sheet'].search([('serie_id', '=', line.serie_id.id)], limit=1).id if getattr(line, 'serie_id', False) else False,
                    })
                    for line in po.order_line if not line.display_type
                ],
            })
            po.venta = sale.id
            po.sale_ids = sale

    @api.depends('order_line.equivalent_seller_id')
    def _compute_partner_by_equivalent_product(self):
        for order in self:
            if order.partner_id:
                continue
            line = order.order_line.filtered(lambda x: getattr(x, 'equivalent_seller_id', False))[:1]
            if line:
                order.partner_id = line.equivalent_seller_id.id


class SensovaderPurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    serie_id = fields.Many2one('machine.serie', string='Serie', copy=False)
    is_machine = fields.Boolean(string='Es una máquina', related='product_id.product_tmpl_id.is_machine')

    equivalent_product_ids = fields.Many2many(
        'product.product',
        relation='purchase_order_line_equivalent_product_rel',
        column1='purchase_order_line_id',
        column2='product_id',
        string='Referencias equivalentes disponibles',
        compute='_compute_equivalent',
    )
    equivalent_product_id = fields.Many2one('product.product', string='Referencia equivalente')
    equivalent_seller_id = fields.Many2one('res.partner', string='Proveedor equivalente')

    @api.onchange('serie_id')
    def _onchange_serie_id(self):
        if self.serie_id:
            self.product_qty = 1

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('serie_id'):
                vals['product_qty'] = 1
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('serie_id'):
            vals['product_qty'] = 1
        return super().write(vals)

    def _prepare_stock_moves(self, picking):
        res = super()._prepare_stock_moves(picking)
        if self.serie_id and res:
            res[0].update({'serie_id': self.serie_id.id})
        return res

    @api.depends('product_id')
    def _compute_equivalent(self):
        for line in self:
            tmpl = line.product_id.product_tmpl_id
            line.equivalent_product_ids = [(6, 0, getattr(tmpl, 'equivalent_product_ids', self.env['product.product']).ids)]

    @api.onchange('equivalent_product_id')
    def onchange_equivalent_product(self):
        if self.equivalent_product_id:
            if self.equivalent_product_id.seller_ids and not self.order_id.partner_id:
                self.equivalent_seller_id = self.equivalent_product_id.seller_ids[0].name.id
            self.product_id = self.equivalent_product_id
            self.equivalent_product_id = False
