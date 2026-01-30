# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    active = fields.Boolean('Activo', default=True)
    date_next_itv = fields.Date('Fecha próxima ITV')
    date_meetings = fields.Datetime('Fecha cita')
    itv_state = fields.Selection([
        ('pending', 'Pendiente'),
        ('dated', 'Con cita'),
        ('done', 'Hecho'),
    ], 'Estado ITV', compute='_compute_itv_state')
    itv_mail_sent = fields.Boolean('Se envió email ITV')

    def _compute_itv_state(self):
        for record in self:
            if not record.active:
                record.itv_state = 'done'
            elif record.date_meetings:
                record.itv_state = 'dated'
            else:
                record.itv_state = 'pending'

    @api.model
    def cron_send_itv_mails(self):
        mail_template = self.env.ref('sensovader.itv_notification_mail_template', raise_if_not_found=False)
        activity_type = self.env.ref('sensovader.mail_act_inspeccion_itv', raise_if_not_found=False)
        if not activity_type or not mail_template:
            return

        mails_to_send = self.search([
            ('activity_type_id', '=', activity_type.id),
            ('date_deadline', '=', fields.Date.today()),
            ('itv_mail_sent', '=', False),
        ])
        for record in mails_to_send:
            try:
                mail_template.send_mail(record.id, force_send=True)
                record.itv_mail_sent = True
            except Exception:
                _logger.error('Error enviando email ITV, registro: %s.', record.id, exc_info=True)

    def unlink(self):
        activity_type = self.env.ref('sensovader.mail_act_inspeccion_itv', raise_if_not_found=False)
        if activity_type:
            to_unlink = self.filtered_domain([('activity_type_id', '!=', activity_type.id)])
            (self - to_unlink).write({'active': False})
            return super(MailActivity, to_unlink).unlink()
        return super().unlink()


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    def action_view_itv(self):
        self.ensure_one()
        activity_type = self.env.ref('sensovader.mail_act_inspeccion_itv', raise_if_not_found=False)
        if not activity_type:
            raise ValidationError('No se encontró el tipo de actividad ITV, consulte con el administrador del sistema.')

        tree_view = self.env.ref('sensovader.mail_activity_itv_view_tree', raise_if_not_found=False)
        form_view = self.env.ref('sensovader.mail_activity_view_form', raise_if_not_found=False)

        return {
            'type': 'ir.actions.act_window',
            'name': 'ITV',
            'res_model': 'mail.activity',
            'domain': [
                ('activity_type_id', '=', activity_type.id),
                ('res_model', '=', 'fleet.vehicle'),
                ('res_id', '=', self.id),
            ],
            'view_mode': 'tree,form',
            'views': [
                (tree_view.id if tree_view else False, 'tree'),
                (form_view.id if form_view else False, 'form'),
            ],
            'context': {
                'default_activity_type_id': activity_type.id,
                'default_res_id': self.id,
                'default_res_model': 'fleet.vehicle',
                'search_default_all_activities': True,
            }
        }
