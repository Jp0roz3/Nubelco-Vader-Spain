# -*- coding: utf-8 -*-
from odoo import fields, models


class AccountPaymentMode(models.Model):
    _inherit = 'account.payment.mode'

    show_in_printed_invoice = fields.Boolean('Mostrar cuentas al imprimir factura', default=False)
    show_customer_acc_invoice = fields.Boolean('Mostrar cuentas de cliente factura', default=False)
