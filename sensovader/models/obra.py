# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SensovaderObra(models.Model):
    _name = 'sensovader.obra'
    _description = 'Obra'
    _order = 'id desc'

    name = fields.Char('Código', readonly=True, default='Nuevo')
    company_id = fields.Many2one('res.company', 'Empresa')
    partner_id = fields.Many2one('res.partner', 'Cliente')
    machine_id = fields.Many2one('machine.sheet', 'Máquina')
    problem = fields.Text('Problema')
    notes = fields.Text('Observaciones')
    state = fields.Selection([('open', 'Abierto'), ('closed', 'Cerrado')], 'Estado', default='open')
    active = fields.Boolean('Activo', default=True)

    @api.model
    @api.returns('self', lambda value: value.ids)
    def import_csv(self, csv):
        vals_list = []
        for row in csv:
            vals_list.append({
                'name': row.get('codigo'),
                'partner_id': self._get_or_create_client(row).id,
                'machine_id': self._get_or_create_machine(row).id,
                'problem': row.get('problema'),
                'notes': row.get('observacio'),
                'state': 'open' if row.get('estado') == '1' else 'closed' if row.get('estado') == '2' else False,
                'active': row.get('borrado') == '0',
            })
        return self.create(vals_list)

    @api.model
    def _get_or_create_client(self, row):
        code = (row.get('cliente') or '').strip()
        if not code:
            return self.env['res.partner'].browse()
        partner = self.env['res.partner'].sudo().with_context(active_test=True).search([('codigo', '=', code)], limit=1)
        if not partner:
            partner = self.env['res.partner'].sudo().create({
                'codigo': code,
                'name': row.get('nomclient'),
                'phone': row.get('telefon'),
            })
        return partner

    @api.model
    def _get_or_create_machine(self, row):
        serie_name = (row.get('serie') or '').strip()
        if not serie_name:
            return self.env['machine.sheet'].browse()

        machine = self.env['machine.sheet'].sudo().search([('serie_id.name', '=', serie_name)], limit=1)
        if not machine:
            serie = self.env['machine.serie'].sudo().search([('name', '=', serie_name)], limit=1)
            if not serie:
                serie = self.env['machine.serie'].sudo().create({'name': serie_name})
            machine = self.env['machine.sheet'].sudo().create({
                'serie_id': serie.id,
                'modelo': row.get('modelo') or serie_name,
            })
        return machine

    @api.model_create_multi
    def create(self, vals_list):
        seq_obj = self.env['ir.sequence']
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'Nuevo':
                vals['name'] = seq_obj.next_by_code('sensovader.obra')
        return super().create(vals_list)
