# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SelectEquivalentProductWizard(models.TransientModel):
    _name = 'product.equivalent.wizard'
    _description = 'Seleccionar referencia equivalente'

    # TODO: Este wizard no tiene lógica todavía en el código recibido.
    # Si existe una vista XML o métodos adicionales, pásamelos para completarlo en v18.
    # De momento se deja el modelo para evitar errores de importación si alguna vista lo referencia.
