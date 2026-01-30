# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'
    _description = 'Hr employee extension'

    ayco_code = fields.Char(string='Código Ayco')
