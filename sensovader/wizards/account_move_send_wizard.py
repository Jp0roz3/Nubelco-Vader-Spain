
# -*- coding: utf-8 -*-
from odoo import api, fields, models


class AccountMoveSendWizard(models.TransientModel):
    """Odoo 18: asistente de envío de facturas (account.move.send.wizard).
    Fuerza a NO notificar seguidores por defecto.
    """

    _inherit = 'account.move.send.wizard'

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        for fname in (
            'notify_followers',
            'notify_follower',
            'mail_notify_followers',
            'mail_notify_follower',
            'notify_document_followers',
        ):
            if fname in self._fields:
                res[fname] = False
        return res


class AccountMoveSendBatchWizard(models.TransientModel):
    """Wizard de envío masivo (account.move.send.batch.wizard)."""

    _inherit = 'account.move.send.batch.wizard'

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        for fname in (
            'notify_followers',
            'notify_follower',
            'mail_notify_followers',
            'mail_notify_follower',
            'notify_document_followers',
        ):
            if fname in self._fields:
                res[fname] = False
        return res
