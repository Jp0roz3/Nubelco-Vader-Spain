# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_is_zero


class SensovaderSaleOrder(models.Model):
    _inherit = 'sale.order'

    serie = fields.Many2one('sensovader.serie')
    texto_serie = fields.Html()
    texto_cliente = fields.Html()
    activarSeries = fields.Boolean(related='company_id.activarSeries')
    compra = fields.Many2one('purchase.order', string='Compra', copy=False)
    purchase_ids = fields.Many2many('purchase.order', 'sale_purchase_order_rel', 'sale_id', 'purchase_id', 'Compras', copy=False)

    # printing options
    print_product_image = fields.Boolean(string='Imprimir imagen de producto')
    print_product_code = fields.Boolean(string='Imprimir código de producto')

    service_count = fields.Integer('Servicios', compute='_compute_service_count')
    service_ids = fields.Many2many('sensovader.general.service', string='Servicios', relation='service_sale_rel',
                                   column1='sale_id', column2='service_id', copy=False)

    @api.depends('service_ids')
    def _compute_service_count(self):
        for order in self:
            order.service_count = len(order.service_ids)

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        if self.serie:
            invoice_vals['serie'] = self.serie.id
            move_type = invoice_vals.get('move_type') or invoice_vals.get('type')
            aux_journal = self.serie.obtenerDiario(tipo='factura', invoice_type=move_type)
            if aux_journal:
                invoice_vals['journal_id'] = aux_journal.id
            invoice_vals['texto_cliente'] = self.partner_id.notas_documento
        return invoice_vals

    def create_purchase_order(self):
        for so in self:
            compra = self.env['purchase.order'].create({
                'partner_id': so.company_id.partner_id.id,
                'venta': so.id,
                'date_order': so.date_order,
                'order_line': [
                    (0, 0, {
                        'name': line.name,
                        'product_id': line.product_id.id,
                        'product_qty': line.product_uom_qty,
                        'price_unit': line.price_unit,
                        'product_uom': line.product_uom.id,
                        'date_planned': so.date_order,
                        'serie_id': line.machine_id.serie_id.id if line.machine_id else False,
                    })
                    for line in so.order_line if line.product_id
                ],
            })
            so.compra = compra.id
            so.purchase_ids = compra

    def create_service(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'wzd.create.service.from.so',
            'views': [(self.env.ref('sensovader.wzd_create_service_from_so_view_form').id, 'form')],
            'view_mode': 'form',
            'target': 'new',
            'name': 'Crear servicio',
            'context': {'default_order_id': self.id},
        }

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for tRes in records:
            if tRes.origin:
                purchase_order = self.env['purchase.order'].search([('name', '=', tRes.origin)], limit=1)
                if purchase_order:
                    tRes.compra = purchase_order.id
                    purchase_order.venta = tRes.id
                    tRes.purchase_ids = purchase_order

            if tRes.company_id and tRes.company_id.activarSeries and tRes.serie:
                seq_date = fields.Datetime.context_timestamp(tRes, fields.Datetime.to_datetime(tRes.date_order))
                tNumero = tRes.serie.siguienteNumero(tipo='presupuesto', seq_date=seq_date)
                if tNumero:
                    tRes.name = tNumero
        return records

    def write(self, vals):
        serie = self.env['sensovader.serie'].browse(vals['serie']) if vals.get('serie') else False
        other = self.filtered(lambda rec: rec.serie != serie) if serie else self.browse()
        res = super().write(vals)
        if serie:
            for record in other:
                seq_date = fields.Datetime.context_timestamp(record, fields.Datetime.to_datetime(record.date_order))
                new_name = serie.siguienteNumero(tipo='presupuesto', seq_date=seq_date)
                if new_name:
                    record.name = new_name
        return res

    @api.onchange('company_id')
    def cambiarEmpresa(self):
        if self.company_id:
            self.serie = self.company_id.obtenerSerie(tipo='presupuesto')
            return {'domain': {'serie': [('empresa', '=', self.company_id.id)]}}

    @api.onchange('partner_id')
    def cambiarContacto(self):
        if self.partner_id:
            self.texto_cliente = self.partner_id.notas_documento

    @api.onchange('serie')
    def cambiarSerie(self):
        if self.serie:
            self.texto_serie = self.serie.obtenerTexto(tipo='presupuesto')

    def action_confirm(self):
        res = super().action_confirm()
        order_visited = []
        for order in self:
            for line in order.order_line.filtered(lambda l: l.machine_id):
                if line.order_id.id not in order_visited:
                    line.machine_id.last_customer = line.order_id.partner_id
                    order_visited.append(line.order_id.id)
        return res

    def _get_invoiceable_lines(self, final=False):
        invoiceable_line_ids = []
        pending_section = None
        precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')
        for line in self.order_line:
            if line.display_type == 'line_section':
                pending_section = line
                continue
            if not line.is_downpayment and (line.display_type != 'line_note' and float_is_zero(line.product_uom_qty, precision_digits=precision)):
                continue
            if line.product_uom_qty > 0 or (line.product_uom_qty < 0 and final) or line.display_type == 'line_note':
                if line.display_type or (line.product_uom_qty - line.qty_invoiced > 0):
                    if pending_section:
                        invoiceable_line_ids.append(pending_section.id)
                        pending_section = None
                    invoiceable_line_ids.append(line.id)
            elif line.is_downpayment and line.qty_invoiced > 0:
                invoiceable_line_ids.append(line.id)
        return self.env['sale.order.line'].browse(invoiceable_line_ids)

    def action_view_service_ids(self):
        self.ensure_one()
        tree_view_id = self.env.ref('sensovader.sensovader_service_tree').id
        form_view_id = self.env.ref('sensovader.sensovader_service_form').id
        serv_ids = self.env['sensovader.servicio'].search([('service_id', 'in', self.service_ids.ids)], limit=self.service_count)
        return {
            'name': 'Servicios del pedido',
            'view_mode': 'tree,form',
            'res_model': 'sensovader.servicio',
            'views': [(tree_view_id, 'tree'), (form_view_id, 'form')],
            'type': 'ir.actions.act_window',
            'context': self._context,
            'domain': [('id', 'in', serv_ids.ids)],
            'target': 'current',
        }


class SensovaderSaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    serie_id = fields.Many2one('machine.serie', string='Serie', related='machine_id.serie_id')
    machine_id = fields.Many2one('machine.sheet', string='Máquina')
    is_machine = fields.Boolean(string='Es una máquina', related='product_id.product_tmpl_id.is_machine')

    equivalent_product_ids = fields.Many2many(
        'product.product',
        relation='sale_order_line_equivalent_product_rel',
        column1='sale_order_line_id',
        column2='product_id',
        string='Referencias equivalentes disponibles',
        compute='_compute_equivalent',
    )
    equivalent_product_id = fields.Many2one('product.product', string='Referencia equivalente')

    def _prepare_procurement_values(self, group_id=False):
        res = super()._prepare_procurement_values(group_id)
        res.update({'serie_id': self.serie_id.id})
        res.update({'machine_model': self.machine_id.modelo if self.machine_id else False})
        return res

    @api.onchange('product_id')
    def onchange_product_id_machine(self):
        if self.product_id:
            machine_ids = self.env['machine.sheet'].sudo().search([('product_id', '=', self.product_id.id)]).ids
            return {'domain': {'machine_id': [('id', 'in', machine_ids)]}}
        return {'domain': {'machine_id': [('id', 'in', [])]}}

    @api.constrains('machine_id')
    def _check_machine_id(self):
        for line in self:
            if line.machine_id and line.product_id != line.machine_id.product_id:
                raise ValidationError(
                    f"Máquina {line.machine_id.display_name} es de tipo {line.machine_id.product_id.display_name} en lugar de {line.product_id.display_name}"
                )

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        res['quantity'] = (self.product_uom_qty - self.qty_invoiced) if not self.is_downpayment else self.qty_to_invoice
        if self.display_type:
            res['account_id'] = False
        return res

    @api.depends('product_id')
    def _compute_equivalent(self):
        for line in self:
            tmpl = line.product_id.product_tmpl_id
            line.equivalent_product_ids = [(6, 0, getattr(tmpl, 'equivalent_product_ids', self.env['product.product']).ids)]

    @api.onchange('equivalent_product_id')
    def onchange_equivalent_product(self):
        if self.equivalent_product_id:
            self.product_id = self.equivalent_product_id
            self.equivalent_product_id = False


class SensovaderStockPicking(models.Model):
    _inherit = 'stock.picking'

    serie = fields.Many2one('sensovader.serie')
    texto_serie = fields.Html()
    texto_cliente = fields.Html()
    activarSeries = fields.Boolean(related='company_id.activarSeries')

    portes = fields.Selection([('debit', 'Débitos'), ('payed', 'Pagados')], string='Portes')
    carrier_id = fields.Many2one('res.partner', string='Transportista')

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for tRes in records:
            if not tRes.serie and tRes.sale_id:
                tRes.serie = tRes.sale_id.serie
            if tRes.company_id and tRes.company_id.activarSeries and tRes.serie:
                seq_date = fields.Datetime.context_timestamp(tRes, fields.Datetime.to_datetime(tRes.scheduled_date))
                tNumero = tRes.serie.siguienteNumero(tipo='albaran', seq_date=seq_date)
                if tNumero:
                    tRes.name = tNumero
        return records

    @api.onchange('company_id')
    def cambiarEmpresa(self):
        if self.company_id and self.company_id.activarSeries:
            self.serie = self.company_id.obtenerSerie(tipo='albaran')
            return {'domain': {'serie': [('empresa', '=', self.company_id.id)]}}

    @api.onchange('partner_id')
    def cambiarContacto(self):
        if self.partner_id:
            self.texto_cliente = self.partner_id.notas_documento

    @api.onchange('serie')
    def cambiarSerie(self):
        if self.serie:
            self.texto_serie = self.serie.obtenerTexto(tipo='albaran')

    def _update_invoice_state(self, invoice_state):
        if hasattr(super(), '_update_invoice_state') and hasattr(self, 'invoice_state'):
            if invoice_state == 'invoiced':
                records = self.filtered(lambda r: r.invoice_state != invoice_state)
                for picking in records:
                    if not any(move.invoice_state == 'none' for move in getattr(picking, 'move_lines', [])):
                        picking.write({'invoice_state': invoice_state})
                return records
            return super()._update_invoice_state(invoice_state=invoice_state)
        return self
