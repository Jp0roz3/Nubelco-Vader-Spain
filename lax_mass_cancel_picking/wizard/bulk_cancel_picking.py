# -*- coding: utf-8 -*-
from odoo import models, _
from odoo.exceptions import ValidationError

class BulkCancelPicking(models.TransientModel):
    _name = "bulk.cancel.picking"
    _description = "Bulk Cancel Picking"

    def bulk_cancel_picking(self):
        model = self._context.get('active_model')
        records = self.env[model].browse(self._context.get('active_ids', []))

        for rec in records:
            if model in ("sale.order", "stock.picking"):
                if hasattr(rec, 'action_cancel'):
                    rec.action_cancel()
                else:
                    raise ValidationError(_("This Odoo build has no 'action_cancel' on %s.") % model)
            elif model in ("purchase.order", "account.move"):
                if hasattr(rec, 'button_cancel'):
                    rec.button_cancel()
                else:
                    raise ValidationError(_("This Odoo build has no 'button_cancel' on %s.") % model)
        return True
