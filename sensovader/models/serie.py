# -*- coding: utf-8 -*-
import logging
from odoo import fields, models

_logger = logging.getLogger(__name__)


class SensovaderSerie(models.Model):
    _name = 'sensovader.serie'
    _description = 'Serie de sensovader'

    empresa = fields.Many2one('res.company')
    name = fields.Char()
    descripcion = fields.Char()
    note = fields.Text(string='Nota')
    configuraciones = fields.One2many('sensovader.serie_configuracion', 'serie')
    active = fields.Boolean('Activo', default=True)

    def siguienteNumero(self, tipo='presupuesto', seq_date=None):
        self.ensure_one()
        conf = self.configuraciones.filtered(lambda x: x.tipo == tipo)
        if conf:
            return conf[0].secuencia.next_by_id(sequence_date=seq_date)
        return False

    def obtenerTexto(self, tipo='presupuesto'):
        self.ensure_one()
        conf = self.configuraciones.filtered(lambda x: x.tipo == tipo)
        return conf[:1].texto if conf else False

    def obtenerDiario(self, tipo='presupuesto', invoice_type='out_invoice'):
        self.ensure_one()
        if tipo != 'factura':
            conf = self.configuraciones.filtered(lambda x: x.tipo == tipo)
        else:
            conf = self.configuraciones.filtered(lambda x: x.tipo == tipo and x.invoice_type == invoice_type)
        return conf[:1].diario if conf else False


class SensovaderSerieConfiguracion(models.Model):
    _name = 'sensovader.serie_configuracion'
    _description = 'Configuración de serie de sensovader'

    serie = fields.Many2one('sensovader.serie', required=True)
    tipo = fields.Selection([
        ('presupuesto', 'Presupuesto/Pedido'),
        ('albaran', 'Albarán/Orden de entrega'),
        ('factura', 'Factura'),
    ], required=True)
    invoice_type = fields.Selection([
        ('out_invoice', 'Factura Cliente'),
        ('in_invoice', 'Factura Proveedor'),
    ], string='Tipo Factura')
    secuencia = fields.Many2one('ir.sequence')
    texto = fields.Html()
    diario = fields.Many2one('account.journal')
