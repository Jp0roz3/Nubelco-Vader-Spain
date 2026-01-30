# -*- coding: utf-8 -*-
from odoo import fields, models


class InvoiceDownloadAttachments(models.TransientModel):
    _name = 'invoice.download.attachment'
    _description = 'Download invoices attachment assistant'

    date_start = fields.Datetime(string='Desde', required=True)
    date_end = fields.Datetime(string='Hasta', required=True)
    company_id = fields.Many2one('res.company', string='Compañía', required=True)
    type = fields.Selection([
        ('out_invoice', 'Clientes'),
        ('in_invoice', 'Proveedor'),
        ('both', 'Ambos'),
    ], string='Tipo de factura', default='in_invoice', required=True)

    def get_invoice_attachments(self):
        self.ensure_one()
        # account.move.invoice_date es Date; convertimos datetime -> date para dominio
        start_date = fields.Date.to_date(self.date_start)
        end_date = fields.Date.to_date(self.date_end)

        domain = [
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date),
            ('company_id', '=', self.company_id.id),
        ]
        if self.type == 'in_invoice':
            domain.append(('move_type', '=', 'in_invoice'))
        elif self.type == 'out_invoice':
            domain.append(('move_type', '=', 'out_invoice'))
        # both => sin filtro extra

        invoice_ids = self.env['account.move'].search(domain).ids
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/invoice/download_attachments?invoice_ids={}'.format(invoice_ids),
            'target': 'self',
        }
