# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ProductsQuotations(models.TransientModel):
    _name = 'wzd.prod.quotations.customer'
    _description = 'Product offerted to customers'

    partner_ids = fields.Many2many(
        'res.partner',
        'prod_quest_by_partners_rel',
        'wizard_id',
        'partner_id',
        string='Clientes',
    )

    def get_products_offerted(self):
        self.ensure_one()
        if self.partner_ids:
            return self.env['ir.actions.report']._get_report_from_name(
                'sensovader.report_product_offerted'
            ).report_action(self, data={'partner_ids': self.partner_ids.ids})
        raise ValidationError(_('Debe seleccionar al menos un cliente'))
