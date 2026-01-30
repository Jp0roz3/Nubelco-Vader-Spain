# -*- coding: utf-8 -*-
from odoo import models, _
from odoo.exceptions import ValidationError

class BulkSetDraft(models.TransientModel):
    _name = "bulk.set.draft"
    _description = "Bulk Set Draft"

    def _ensure_canceled(self, recs, label):
        bad = recs.filtered(lambda r: r.state != 'cancel')
        if bad:
            raise ValidationError(_("{} must be in 'Cancelled' state!").format(label))

    def bulk_draft_set(self):
        model = self._context.get('active_model')
        recs = self.env[model].browse(self._context.get('active_ids', []))
        if not recs:
            return True

        if model == 'sale.order':
            self._ensure_canceled(recs, "Sale Order")
            if hasattr(recs, 'action_draft'):
                recs.action_draft()
            else:
                raise ValidationError(_("This Odoo build has no 'action_draft' on sale.order."))

        elif model == 'stock.picking':
            self._ensure_canceled(recs, "Picking")
            if hasattr(recs, 'action_set_draft'):
                recs.action_set_draft()
            else:
                raise ValidationError(_("This Odoo build has no 'action_set_draft' on stock.picking."))

        elif model == 'account.move':
            self._ensure_canceled(recs, "Invoice")
            if hasattr(recs, 'button_draft'):
                recs.button_draft()
            else:
                raise ValidationError(_("This Odoo build has no 'button_draft' on account.move."))

        elif model == 'purchase.order':
            self._ensure_canceled(recs, "Purchase Order")
            if hasattr(recs, 'button_draft'):
                recs.button_draft()
            else:
                raise ValidationError(_("This Odoo build has no 'button_draft' on purchase.order."))
        return True
