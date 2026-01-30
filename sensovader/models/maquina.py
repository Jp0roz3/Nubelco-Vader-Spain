# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, tools
from odoo.exceptions import ValidationError
from odoo.osv import expression

_logger = logging.getLogger(__name__)


class MachineSerie(models.Model):
    _name = 'machine.serie'
    _description = 'Serie de maquina'

    _sql_constraints = [
        ('serie_name_unique', 'unique(name,company_id)', 'Ya existe la serie.')
    ]

    name = fields.Char(string='Serie', required=True, index=True)
    machine_sheet_id = fields.Many2one('machine.sheet', string='Máquina', ondelete='cascade', index=True)
    customer_id = fields.Many2one('res.partner', string='Cliente', related='machine_sheet_id.last_customer', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, readonly=True)


class MachineContractType(models.Model):
    _name = 'machine.contract.type'
    _description = 'Tipo de contrato'

    name = fields.Char(string='Contrato', required=True)
    code = fields.Char(string='Código', required=True)


class MachineGuarantee(models.Model):
    _name = 'machine.guarantee'
    _description = 'Garantía/Contrato'

    machine_sheet_id = fields.Many2one('machine.sheet', string='Máquina')
    started_date = fields.Date(string='Puesta en Marcha')
    guarantee_date = fields.Date(string='Inicio Garantía')
    guarantee_date_end = fields.Date(string='Fin Garantía')
    contract_date = fields.Date(string='Inicio Contrato')
    contract_date_end = fields.Date(string='Fin Contrato')
    machine_contract_type_id = fields.Many2one('machine.contract.type', string='Tipo Contrato')

    def _default_customer(self):
        return self._context.get('customer')

    customer_id = fields.Many2one('res.partner', string='Cliente', default=_default_customer)


class MachineSheet(models.Model):
    _name = 'machine.sheet'
    _description = 'Ficha de la máquina'
    _rec_name = 'name'

    name = fields.Char(string='Máquina', compute='_compute_machine_name', store=True, copy=False)
    serie_id = fields.Many2one('machine.serie', string='Serie', required=True, copy=False)
    modelo = fields.Char(string='Modelo', required=True)
    last_customer = fields.Many2one('res.partner', string='Cliente')
    old_customer_ids = fields.Many2many('res.partner.machine.log', string='Histórico Clientes')
    ubicacion = fields.Char(string='Ubicación')
    product_id = fields.Many2one('product.product', string='Producto', ondelete='restrict')
    sale_line_ids = fields.One2many('sale.order.line', 'machine_id', string='Linea de Ventas')
    stock_move_ids = fields.One2many('stock.move', 'machine_id', string='Movimiento Almacén')
    sale_ids = fields.Many2many('sale.order', string='Ventas', compute='_compute_sale_ids', store=True)
    purchase_ids = fields.Many2many('purchase.order', string='Compras')
    log_ids = fields.One2many('machine.serv.log', 'machine_sheet_id', string='Historial', readonly=True)
    active = fields.Boolean(string='Activa', default=True)
    state = fields.Selection([
        ('normal', 'Normal'),
        ('guaranty', 'Garantía'),
        ('contract', 'Bajo contrato'),
        ('achatarrado', 'Achatarrado'),
    ], string='Estado', default='normal')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, readonly=True)
    guarantee_ids = fields.One2many('machine.guarantee', 'machine_sheet_id', string='Garantía')
    obra_ids = fields.One2many('sensovader.obra', 'machine_id', string='Obras')

    _sql_constraints = [
        ('serie_id_unique', 'unique(serie_id)', 'Ya existe una ficha asociada a la serie.')
    ]

    @api.depends('serie_id', 'product_id', 'modelo')
    def _compute_machine_name(self):
        for machine in self:
            if machine.modelo:
                machine.name = machine.modelo
            else:
                machine.name = (machine.serie_id.name or '') + (machine.product_id.name if machine.product_id else '')

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        args = args or []
        domain = ['|', ('name', operator, name), ('serie_id.name', operator, name)]
        ids = self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)
        return self.browse(ids).name_get()

    def name_get(self):
        return [(rec.id, f"{rec.name} ({rec.serie_id.name or ''})") for rec in self]

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for created in records:
            if created.serie_id and (created.serie_id.machine_sheet_id.id != created.id or not created.serie_id.machine_sheet_id):
                created.serie_id.machine_sheet_id = created
            if created.last_customer:
                # append log
                log_vals = {
                    'partner_id': created.last_customer.id,
                    'serie_id': created.serie_id.id,
                    'modelo': created.modelo,
                    'ubicacion': created.ubicacion,
                    'machine_sheet_id': created.id,
                }
                new_log = self.env['res.partner.machine.log'].sudo().create(log_vals)
                created.old_customer_ids = [(4, l.id) for l in created.old_customer_ids] + [(4, new_log.id)]
        return records

    def write(self, values):
        res = super().write(values)
        for machine in self:
            if 'serie_id' in values and machine.serie_id and machine.serie_id.machine_sheet_id.id != machine.id:
                machine.serie_id.machine_sheet_id = machine

            # Append log on relevant changes
            tracked_keys = {'last_customer', 'serie_id', 'modelo', 'ubicacion'}
            if tracked_keys.intersection(values.keys()):
                log_vals = {
                    'machine_sheet_id': machine.id,
                    'partner_id': values.get('last_customer') or machine.last_customer.id,
                    'serie_id': values.get('serie_id') or machine.serie_id.id,
                    'modelo': values.get('modelo') or machine.modelo,
                    'ubicacion': values.get('ubicacion') or machine.ubicacion,
                }
                new_log = self.env['res.partner.machine.log'].sudo().create(log_vals)
                machine.old_customer_ids = [(4, l.id) for l in machine.old_customer_ids] + [(4, new_log.id)]
        return res

    @api.depends('sale_line_ids.machine_id')
    def _compute_sale_ids(self):
        for machine in self:
            machine.sale_ids = [(6, 0, machine.sale_line_ids.mapped('order_id').ids)]


class MachineServLog(models.Model):
    _name = 'machine.serv.log'
    _description = 'Historial sobre la máquina'
    _auto = False

    name = fields.Char(string='Código')
    log_text = fields.Html(string='Modificaciones')
    log_solu = fields.Html(string='Solución')
    service_id = fields.Many2one('sensovader.general.service', string='Servicio', ondelete='cascade', index=True)
    machine_sheet_id = fields.Many2one('machine.sheet', string='Máquina', ondelete='cascade')
    date = fields.Datetime(string='Fecha Entrada')
    date_end = fields.Datetime(string='Fecha Destino')

    def init(self):
        tools.drop_view_if_exists(self._cr, self._table)
        self._cr.execute(f"""
            CREATE OR REPLACE VIEW {self._table} as
            SELECT
                t.id as id,
                t.id as service_id,
                t.name as name,
                t.machine as machine_sheet_id,
                t.date as date,
                t.date_end as date_end,
                t.solution as log_solu,
                t.service as log_text
            FROM sensovader_general_service t
            WHERE t.active = true
        """)

    def open_machine(self):
        self.ensure_one()
        if self.service_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Servicio',
                'res_model': 'sensovader.general.service',
                'res_id': self.service_id.id,
                'target': 'new',
                'view_mode': 'form',
            }


class PartnerMachineLog(models.Model):
    _name = 'res.partner.machine.log'
    _description = 'Machine Partners log'
    _order = 'create_date DESC'

    machine_sheet_id = fields.Many2one('machine.sheet', string='Máquina', ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string='Cliente', ondelete='set null', copy=False)
    serie_id = fields.Many2one('machine.serie', string='Serie', copy=False, ondelete='set null')
    ubicacion = fields.Char(string='Ubicación', copy=False)
    modelo = fields.Char(string='Modelo Externo', copy=False)
