# -*- coding: utf-8 -*-
"""Hooks para sensovader (Odoo v18)

- post_init_disable_account_move_autofollow:
  * Apaga el autofollow en message_post de account.move cuando se usa el contexto
    mark_so_as_sent, y marca en 'sent' los borradores.
"""
from typing import Any, Dict
import logging

_logger = logging.getLogger(__name__)

def post_init_disable_account_move_autofollow(cr, registry):
    try:
       from odoo import api
       from odoo.addons.account.models.account_move import AccountMove
    except Exception as e:
       _logger.warning("No se aplicó patch a AccountMove.message_post: %s", e)
       return

    @api.returns('mail.message', lambda value: value.id)
    def _patched_message_post(self, **kwargs: Dict[str, Any]):
        if self.env.context.get('mark_so_as_sent'):
            self.filtered(lambda m: m.state == 'draft').with_context(tracking_disable=True).write({'state': 'sent'})
        return super(AccountMove, self.with_context(mail_post_autofollow=False)).message_post(**kwargs)

    AccountMove.message_post = _patched_message_post
    _logger.info("Patch aplicado: AccountMove.message_post con mail_post_autofollow=False")
