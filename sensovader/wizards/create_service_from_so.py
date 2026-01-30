# -*- coding: utf-8 -*-
"""Wizard para crear servicios desde pedidos (sale.order)"""

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CreateServiceFromSO(models.TransientModel):
    """Este wizard crea un servicio desde una cotización/pedido."""

    _name = 'wzd.create.service.from.so'
    _description = 'Crear servicio desde Pedido'

    order_id = fields.Many2one('sale.order', string='Pedido', required=True)
    machine = fields.Many2one('machine.sheet', string='Máquina')
    serie_id = fields.Many2one('machine.serie', string='Serie')
    service_type = fields.Many2one(
        'sensovader.tipo.servicio',
        string='Tipo de servicio',
        default=lambda self: self.env.ref('sensovader.registro_uno', raise_if_not_found=False).id,
    )
    customer = fields.Many2one(
        'res.partner',
        string='Cliente',
        related='order_id.partner_id',
        store=True,
        readonly=True,
        required=True,
        domain=[('parent_id', '=', False)],
    )
    customer_address = fields.Many2one('res.partner', string='Dirección')
    is_urgent = fields.Boolean(string='Urgente', default=False)

    def _check_customer_machine(self):
        """Valida que la máquina/serie seleccionada pertenezca al cliente del pedido."""
        for wiz in self:
            if not wiz.order_id or not wiz.order_id.partner_id:
                continue
            partner = wiz.order_id.partner_id
            if wiz.machine and wiz.machine.last_customer and wiz.machine.last_customer != partner:
                raise ValidationError(
                    f"Máquina asociada al cliente {wiz.machine.last_customer.name}, y el pedido a - {partner.name} -"
                )
            if wiz.serie_id and wiz.serie_id.machine_sheet_id and wiz.serie_id.machine_sheet_id.last_customer and wiz.serie_id.machine_sheet_id.last_customer != partner:
                raise ValidationError(
                    f"Serie asociada a {wiz.serie_id.machine_sheet_id.last_customer.name}, y el pedido a - {partner.name} -"
                )

    @api.onchange('customer')
    def onchange_customer(self):
        """Define dominio de dirección y máquina."""
        if not self.customer:
            return {
                'domain': {
                    'customer_address': [],
                    'machine': [],
                },
                'value': {
                    'customer_address': False,
                }
            }
        return {
            'domain': {
                'customer_address': [
                    '|',
                    ('id', '=', self.customer.id),
                    '&',
                    ('parent_id', '=', self.customer.id),
                    ('parent_id', '!=', False),
                ],
                'machine': [('id', 'in', self.customer.machine_ids.ids)],
            },
            'value': {
                'customer_address': self.customer.id,
            }
        }

    @api.onchange('machine')
    def onchange_machine(self):
        """Al cambiar máquina, propone serie."""
        if self.machine:
            return {
                'value': {
                    'serie_id': self.machine.serie_id.id,
                },
                'domain': {
                    'serie_id': [('machine_sheet_id', '=', self.machine.id)],
                    'machine': [('id', 'in', self.customer.machine_ids.ids)] if self.customer else [],
                }
            }
        return {
            'domain': {
                'serie_id': [],
                'machine': [('id', 'in', self.customer.machine_ids.ids)] if self.customer else [],
            }
        }

    @api.onchange('serie_id')
    def onchange_serie_id(self):
        """Al cambiar serie, propone máquina de esa serie."""
        if self.serie_id and self.serie_id.machine_sheet_id:
            return {
                'value': {
                    'machine': self.serie_id.machine_sheet_id.id,
                },
                'domain': {
                    'machine': [('serie_id', '=', self.serie_id.id)],
                    'serie_id': [],
                }
            }
        return {
            'domain': {
                'serie_id': [],
                'machine': [('id', 'in', self.customer.machine_ids.ids)] if self.customer else [],
            }
        }

    def create_service(self):
        """Crear un servicio con la información del pedido + máquina/serie."""
        self.ensure_one()
        self._check_customer_machine()

        tree_view_id = self.env.ref('sensovader.sensovader_service_tree').id
        form_view_id = self.env.ref('sensovader.sensovader_service_form').id

        gservice_cls = self.env['sensovader.general.service']
        service_cls = self.env['sensovader.servicio']

        serv_dict = {
            'state': 'draft',
            'name': '',
            'machine': self.machine.id if self.machine else False,
            'serie_id': self.serie_id.id if self.serie_id else False,
            'date': self.order_id.date_order,
            'date_end': getattr(self.order_id, 'validity_date', False) or False,
            'service_type': self.service_type.id if self.service_type else False,
            'customer': self.order_id.partner_id.id,
            'customer_address': self.customer_address.id if self.customer_address else self.order_id.partner_id.id,
            'is_urgent': self.is_urgent,
            'service': False,
            'solution': False,
            'company_id': self.order_id.company_id.id or self.env.company.id,
            'active': True,
            'material_ids': [],
        }

        if self.order_id.order_line:
            service_text = ''.join([
                line.name
                for line in self.order_id.order_line
                if (not line.product_id) and line.display_type
            ])
            serv_dict['service'] = service_text
            serv_dict['material_ids'] = [
                (0, 0, {
                    'product_id': line.product_id.id,
                    'description': line.name or line.product_id.display_name,
                    'price': line.price_unit or 0.0,
                    'qty': line.product_uom_qty or 0.0,
                })
                for line in self.order_id.order_line
                if line.product_id and not line.display_type
            ]

        gcreated = gservice_cls.create(serv_dict)
        screated = service_cls.create({'service_id': gcreated.id}) if gcreated else False
        if gcreated:
            gcreated.sale_ids = [(4, self.order_id.id)]

        return {
            'name': f'Servicio del Pedido ({self.order_id.name})',
            'view_mode': 'tree,form',
            'res_model': 'sensovader.servicio',
            'views': [(tree_view_id, 'tree'), (form_view_id, 'form')],
            'view_id': tree_view_id,
            'type': 'ir.actions.act_window',
            'domain': [('id', '=', screated.id)] if screated else [('id', '=', 0)],
            'context': dict(self.env.context),
            'target': 'current',
        }
