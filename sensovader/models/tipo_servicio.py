# -*- coding: utf-8 -*-
from odoo import fields, models


class SensovaderTipoServicio(models.Model):
    _name = 'sensovader.tipo.servicio'
    _description = 'Tipo de servicio'

    name = fields.Char(string='Nombre', required=True)
