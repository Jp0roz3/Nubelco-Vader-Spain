# -*- coding: utf-8 -*-
import json
from datetime import date
from lxml import etree

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class SensovaderAccountMove(models.Model):
    _inherit = 'account.move'

    serie = fields.Many2one('sensovader.serie')
    texto_serie = fields.Html()
    texto_cliente = fields.Html()
    activarSeries = fields.Boolean(related='company_id.activarSeries')

    @api.constrains('ref', 'move_type', 'partner_id')
    def _check_ref(self):
        for move in self:
            create_bill = self.env.context.get('create_bill', False)
            default_move_type = self.env.context.get('default_move_type') or self.env.context.get('default_type')
            if default_move_type and move.ref and not create_bill:
                if (default_move_type in ('in_invoice', 'in_refund', 'in_receipt')) and move.partner_id:
                    check = self.env['account.move'].search([
                        ('ref', '=', move.ref),
                        ('move_type', '=', 'in_invoice'),
                        ('id', '!=', move.id),
                        ('partner_id', '=', move.partner_id.id),
                    ], limit=1)
                    if check:
                        raise ValidationError(_("Ya existe una factura con igual referencia No. ({})").format(check.name))

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        for move in moves:
            if move.serie:
                inv_type = move.move_type
                journal = move.serie.obtenerDiario(tipo='factura', invoice_type=inv_type)
                if journal:
                    move.journal_id = journal.id
        return moves

    def unlink(self):
        for move in self:
            if self.env.user.has_group('sensovader.sensovader_superusuario') and move.state == 'posted':
                # Cancel posted move then delete
                if hasattr(move, 'button_cancel'):
                    move.button_cancel()
                elif hasattr(move, 'action_cancel'):
                    move.action_cancel()
                elif hasattr(move, 'button_draft'):
                    move.button_draft()
                move.line_ids.unlink()
            else:
                if move.name != '/' and not self._context.get('force_delete'):
                    raise UserError(_("You cannot delete an entry which has been posted once."))
                move.line_ids.unlink()
        return models.Model.unlink(self)

    @api.onchange('company_id')
    def cambiarEmpresa(self):
        if self.company_id and self.company_id.activarSeries:
            if self.move_type == 'out_invoice':
                self.serie = self.company_id.obtenerSerie(tipo='factura')
                journal = self.serie.obtenerDiario(tipo='factura', invoice_type=self.move_type) if self.serie else False
                if journal:
                    self.journal_id = journal
            return {'domain': {'serie': [('empresa', '=', self.company_id.id)]}}

    @api.onchange('partner_id')
    def cambiarContacto(self):
        if self.partner_id:
            self.texto_cliente = self.partner_id.notas_documento

    @api.onchange('serie')
    def cambiarSerie(self):
        if self.serie:
            self.texto_serie = self.serie.obtenerTexto(tipo='factura')
            journal = self.serie.obtenerDiario(tipo='factura', invoice_type=self.move_type)
            if journal:
                self.journal_id = journal

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        ret_val = super().fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
        doc = etree.XML(ret_val['arch'])
        show_series = self.env.user.company_id.activarSeries
        for field in doc.xpath("//field[@name='%s']" % 'serie'):
            modifiers = json.loads(field.get('modifiers', '{}'))
            modifiers['tree_invisible'] = False if show_series else True
            modifiers['column_invisible'] = False if show_series else True
            field.set('modifiers', json.dumps(modifiers))
        ret_val['arch'] = etree.tostring(doc, encoding='unicode')
        return ret_val

    def _recompute_payment_terms_lines(self):
        super()._recompute_payment_terms_lines()
        if self.invoice_payment_term_id and self.invoice_date_due and self.partner_id:
            self.invoice_date_due = self._check_payment_terms_date(self.invoice_date_due)
            for line in self.line_ids:
                if line.date_maturity:
                    line.date_maturity = self._check_payment_terms_date(line.date_maturity)

    def _check_payment_terms_date(self, date_to_correct):
        partner = self.partner_id
        month_aux = date_to_correct.month
        year_aux = date_to_correct.year
        day_aux = date_to_correct.day
        new_day = False

        # febrero
        if month_aux == 2 and (day_aux <= (partner.dia_pago or 0) or day_aux <= (partner.dia_pago2 or 0)):
            if (partner.dia_pago or 0) > 28 or (partner.dia_pago2 or 0) > 28:
                new_day = 1
                month_aux = 3
            elif day_aux <= (partner.dia_pago or 0):
                new_day = partner.dia_pago
            elif day_aux <= (partner.dia_pago2 or 0):
                new_day = partner.dia_pago2
        else:
            if day_aux <= (partner.dia_pago or 0):
                new_day = partner.dia_pago
            elif day_aux <= (partner.dia_pago2 or 0):
                new_day = partner.dia_pago2
            elif (partner.dia_pago or 0) <= day_aux >= (partner.dia_pago2 or 0) and (partner.dia_pago or 0):
                month_aux = month_aux + 1 if month_aux < 12 else 1
                year_aux = year_aux if month_aux != 1 else year_aux + 1
                new_day = partner.dia_pago
            elif (partner.dia_pago or 0) > 0 and (partner.dia_pago2 or 0) == 0 and day_aux >= partner.dia_pago:
                new_day = partner.dia_pago

        if new_day:
            return date(year_aux, month_aux, new_day)
        return date_to_correct
