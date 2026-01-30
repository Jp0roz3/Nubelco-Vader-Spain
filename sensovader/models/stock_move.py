# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockRuleInherit(models.Model):
    _inherit = 'stock.rule'

    def _get_stock_move_values(self, *args, **kwargs):
        """Compatibilidad multi-versión: capturamos values de kwargs o del último argumento posicional."""
        res = super()._get_stock_move_values(*args, **kwargs)
        values = kwargs.get('values')
        if values is None and args:
            # normalmente values es el último argumento
            possible = args[-1]
            if isinstance(possible, dict):
                values = possible
        values = values or {}
        res['serie_id'] = values.get('serie_id')
        res['machine_model'] = values.get('machine_model')
        return res


class StockMove(models.Model):
    _inherit = 'stock.move'

    serie_id = fields.Many2one('machine.serie', string='Serie', copy=False)
    machine_id = fields.Many2one('machine.sheet', string='Máquina', compute='_compute_machine', store=True, copy=False)
    machine_model = fields.Char(string='Modelo Máquina', copy=False)
    is_machine = fields.Boolean(string='Es una máquina', related='product_id.product_tmpl_id.is_machine')

    @api.depends('serie_id', 'state')
    def _compute_machine(self):
        machine_cls = self.env['machine.sheet'].sudo()
        for move in self:
            if move.state == 'done' and move.product_id and move.product_id.is_machine:
                if move.serie_id and move.serie_id.machine_sheet_id and move.serie_id.machine_sheet_id.serie_id != move.serie_id:
                    raise ValidationError(
                        f"Serie {move.serie_id.name} está asociada a una máquina ({move.serie_id.machine_sheet_id.serie_id.name})"
                    )
                if move.serie_id:
                    check_machine = machine_cls.search([('serie_id', '=', move.serie_id.id)], limit=1)
                    if not check_machine:
                        vals = {
                            'serie_id': move.serie_id.id,
                            'product_id': move.product_id.id,
                            'purchase_ids': [(4, move.purchase_line_id.order_id.id)] if move.purchase_line_id else False,
                            'stock_move_ids': [(4, move.id)],
                            'active': True,
                            'modelo': move.machine_model or move.serie_id.name,
                            'company_id': (move.serie_id.company_id.id or move.company_id.id),
                        }
                        machine_cls.create(vals)
                    else:
                        w_vals = {'stock_move_ids': [(4, move.id)]}
                        if move.purchase_line_id:
                            w_vals.update({'purchase_ids': [(4, move.purchase_line_id.order_id.id)]})
                        check_machine.write(w_vals)
                elif move.env.context.get('serie_no_requerida'):
                    continue
                else:
                    raise ValidationError(f"Serie requerida para entrada a almacén. Producto {move.product_id.display_name}.")

    def write(self, vals):
        if vals.get('serie_id'):
            vals.update({'product_uom_qty': 1})
        res = super().write(vals)
        for move in self:
            if move.purchase_line_id and move.serie_id and not move.purchase_line_id.serie_id:
                move.purchase_line_id.serie_id = move.serie_id
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('serie_id'):
                vals.update({'product_uom_qty': 1})
        created = super().create(vals_list)
        for move in created:
            if move.serie_id and move.purchase_line_id and not move.purchase_line_id.serie_id:
                move.purchase_line_id.serie_id = move.serie_id
        return created

    def _update_invoice_state(self, invoice_state):
        # Este método existe si está instalado stock_picking_invoicing u otro módulo.
        if hasattr(super(), '_update_invoice_state'):
            if invoice_state == 'invoiced' and hasattr(self, 'invoice_state'):
                records = self.filtered(lambda r: r.invoice_state == '2binvoiced' or not r.invoice_state)
                if records:
                    records.write({'invoice_state': invoice_state})
                return records
            return super()._update_invoice_state(invoice_state=invoice_state)
        return self
