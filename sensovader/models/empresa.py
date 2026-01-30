# -*- coding: utf-8 -*-
import logging
from odoo import fields, models

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    prefijo_codigo_loco = fields.Char(string='Prefijo código loco', readonly=False, related='company_id.prefijo_codigo_loco')
    po_text = fields.Html(string='Texto pedidos', related='company_id.po_text', readonly=False)


class SensovaderEmpresa(models.Model):
    _inherit = 'res.company'

    imagen_cabecera = fields.Binary()
    activarSeries = fields.Boolean()
    configuraciones = fields.One2many('sensovader.empresa_configuracion', 'empresa', string='Configuraciones')
    comercial = fields.Char('Nombre comercial de la empresa')
    prefijo_codigo_loco = fields.Char(string='Prefijo código loco')
    ayco_code = fields.Char(string='Código Ayco')
    po_text = fields.Html(
        string='Texto pedidos',
        default=(
            'Les informamos que como requisito de calidad se realiza evaluación anual de proveedores basada en el '
            'producto/servicio recibido. En el caso de evaluación negativa/condicionada, se les comunicará. '
            'De no recibir dicha comunicación, se considera APTO. Los nuevos proveedores se evaluarán tras un '
            'período de prueba, en el que se valoraran los mismos criterios de los proveedores históricos.'
        ),
    )

    def obtenerSerie(self, tipo='presupuesto'):
        self.ensure_one()
        conf = self.configuraciones.filtered(lambda x: x.tipo == tipo)
        return conf[:1].serie if conf else False


class SensovaderEmpresaConfiguracion(models.Model):
    _name = 'sensovader.empresa_configuracion'
    _description = 'Configuración empresa'

    empresa = fields.Many2one('res.company', required=True)
    tipo = fields.Selection([
        ('presupuesto', 'Presupuesto/Pedido'),
        ('albaran', 'Albarán/Orden de entrega'),
        ('factura', 'Factura'),
    ], required=True)
    serie = fields.Many2one('sensovader.serie')
