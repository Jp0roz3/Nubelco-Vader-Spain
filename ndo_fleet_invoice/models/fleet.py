# -*- coding: utf-8 -*-
import datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models


class FleetInvoiceMixin(models.AbstractModel):
    _name = 'fleet.invoice.mixin'
    _description = 'Mixin para facturación en Flota'

    invoice_count = fields.Integer(string='# Facturas', compute='_compute_invoice_count')

    def _compute_invoice_count(self):
        for record in self:
            record.invoice_count = len(record.invoice_ids)

    def create_invoice(self):
        """Crear factura de proveedor desde contratos/servicios (Odoo 18)."""
        self.ensure_one()
        partner = self[self._partner_field]
        if not partner:
            return False

        invoice_line_vals = []
        for line in self.cost_ids:
            invoice_line_vals.append((0, 0, {
                'name': line.description or line.cost_subtype_id.display_name,
                'price_unit': line.amount,
                'quantity': 1,
                'tax_ids': [(6, 0, line.tax_ids.ids)],
            }))

        invoice = self.env['account.move'].create({
            'partner_id': partner.id,
            'move_type': 'in_invoice',
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': invoice_line_vals,
        })

        self.invoice_ids |= invoice

        return {
            'type': 'ir.actions.act_window',
            'name': invoice.display_name,
            'res_model': 'account.move',
            'res_id': invoice.id,
            'view_mode': 'form',
            'context': {'default_move_type': 'in_invoice'},
        }

    def action_view_invoices(self):
        self.ensure_one()
        multiple = len(self.invoice_ids) > 1
        return {
            'type': 'ir.actions.act_window',
            'name': 'Facturas' if multiple else self.invoice_ids.display_name,
            'res_model': 'account.move',
            'res_id': False if multiple else self.invoice_ids.id,
            'view_mode': 'tree,form' if multiple else 'form',
            'domain': [('id', 'in', self.invoice_ids.ids)],
            'context': {'create': False, 'default_move_type': 'in_invoice'},
        }


class FleetServiceType(models.Model):
    _inherit = 'fleet.service.type'

    tax_ids = fields.Many2many(
        'account.tax',
        string='Impuestos proveedor',
        domain=[('type_tax_use', '=', 'purchase')],
    )


class FleetVehicleLogService(models.Model):
    _name = 'fleet.vehicle.log.services'
    _inherit = ['fleet.vehicle.log.services', 'fleet.invoice.mixin']

    _partner_field = 'vendor_id'

    invoice_ids = fields.Many2many(
        'account.move',
        'fleet_service_invoice_rel',
        'service_id',
        'invoice_id',
        string='Facturas',
    )

    tax_ids = fields.Many2many(
        'account.tax',
        string='Impuestos proveedor',
        domain=[('type_tax_use', '=', 'purchase')],
    )

    @api.onchange('cost_subtype_id')
    def _onchange_cost_subtype(self):
        for record in self:
            record.tax_ids = record.cost_subtype_id.tax_ids


class FleetVehicleLogContract(models.Model):
    _name = 'fleet.vehicle.log.contract'
    _inherit = ['fleet.vehicle.log.contract', 'fleet.invoice.mixin']

    _partner_field = 'insurer_id'

    invoice_ids = fields.Many2many(
        'account.move',
        'fleet_contract_invoice_rel',
        'contract_id',
        'invoice_id',
        string='Facturas',
    )

    recurrent_invoice = fields.Boolean(string='Factura recurrente', default=True)

    @api.model
    def generate_recurrent_invoices(self):
        contracts = self.search([
            ('recurrent_invoice', '=', True),
            ('cost_frequency', '!=', 'no'),
            ('state', 'not in', ['expired', 'closed']),
        ])

        today = fields.Date.today()
        for contract in contracts:
            if not contract.date:
                continue

            if contract.cost_frequency == 'daily':
                next_invoice_date = today
            elif contract.cost_frequency == 'weekly':
                next_invoice_date = today + relativedelta(weekday=contract.date.weekday())
            elif contract.cost_frequency == 'monthly':
                next_invoice_date = today + relativedelta(day=contract.date.day)
            elif contract.cost_frequency == 'yearly':
                next_invoice_date = today + relativedelta(day=contract.date.day, month=contract.date.month)
            else:
                continue

            if next_invoice_date != today:
                continue

            last_invoice = contract.invoice_ids.sorted(
                lambda i: i.invoice_date or datetime.date(1970, 1, 1)
            )[-1:]

            if (not last_invoice) or (last_invoice.invoice_date and last_invoice.invoice_date < next_invoice_date):
                contract.create_invoice()

    def create_invoice(self):
        self.ensure_one()
        if 'generated_cost_ids' in self._fields:
            self.write({
                'generated_cost_ids': [(0, 0, {
                    'date': fields.Date.today(),
                    'amount': sum(self.cost_ids.mapped('amount')),
                })],
            })
        return super().create_invoice()
