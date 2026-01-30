# -*- coding: utf-8 -*-
import logging
from datetime import datetime
import requests
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class AycoSettings(models.Model):
    _name = 'ayco.api.settings'
    _description = 'Ayco API config (singleton para UI)'

    name = fields.Char('ENDPOINT', required=True, help='Base URL, p.ej.: https://ayco.example.com')
    api_key = fields.Char('X-API-KEY', required=True)

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        recs._sync_to_icp()
        return recs

    def write(self, vals):
        res = super().write(vals)
        self._sync_to_icp()
        return res

    def _sync_to_icp(self):
        ICP = self.env['ir.config_parameter'].sudo()
        for rec in self:
            if rec.name is not None:
                ICP.set_param('sensovader.ayco_rest_base_url', (rec.name or '').rstrip('/'))
            if rec.api_key is not None:
                ICP.set_param('sensovader.ayco_rest_api_key', rec.api_key or '')


class AycoSync(models.Model):
    _name = 'ayco.sync'
    _description = 'Model to store service for sending to Ayco API'

    state = fields.Selection([
        ('to_do', 'Por enviar'),
        ('done', 'Enviado')
    ], string='Estado', default='to_do')

    service_id = fields.Many2one('sensovader.general.service', string='Servicio', ondelete='cascade')

    # ---- Helpers de configuración ----
    def _is_enabled(self):
        ICP = self.env['ir.config_parameter'].sudo()
        return ICP.get_param('sensovader.ayco_enabled', 'False') == 'True'

    def _base_url(self):
        return (self.env['ir.config_parameter'].sudo().get_param('sensovader.ayco_rest_base_url') or '').rstrip('/')

    def _api_key(self):
        return self.env['ir.config_parameter'].sudo().get_param('sensovader.ayco_rest_api_key') or ''

    def _headers(self):
        headers = {
            'X-API-KEY': self._api_key(),
            'Cache-Control': 'no-cache',
            'Content-Type': 'application/json',
            'Accept': '*/*',
            'Connection': 'keep-alive',
            'User-Agent': 'Odoo/18.0 (AYCO Integration)'
        }
        return headers

    # ---- Punto de entrada (cron/acción) ----
    def sent_to_ayco(self):
        if not self._is_enabled():
            _logger.info('AYCO deshabilitado: no se enviará nada (sent_to_ayco).')
            return
        sync_ids = self.env['ayco.sync'].sudo().search([('state', '=', 'to_do')], limit=10)
        for sync in sync_ids:
            response = None
            try:
                srv = sync.service_id
                if getattr(srv, 'is_service', False):
                    response = self._send_service(srv)
                elif getattr(srv, 'is_obra', False):
                    response = self._send_obra(srv)
                elif getattr(srv, 'is_installation', False):
                    response = self._send_installation(srv)
                else:
                    _logger.warning('Tipo de servicio no reconocido para %s', srv.id)
                    continue
                if response and hasattr(response, 'ok') and response.ok and response.status_code in (200, 201):
                    sync.state = 'done'
                    srv.write({'state': 'sent', 'date_sent': fields.Datetime.now()})
                else:
                    if response is None:
                        _logger.warning('No se ejecutó request (posible guard o error previo).')
                    else:
                        _logger.error('Respuesta no OK: %s %s', response.status_code, getattr(response, 'text', ''))
            except Exception as e:
                _logger.exception('Error enviando a AYCO: %s', e)

    # ---- Envíos específicos ----
    def _rest_post(self, path, payload, timeout=15.0):
        if not self._is_enabled():
            _logger.warning('AYCO deshabilitado: omitida llamada a %s', path)
            return None
        base = self._base_url()
        if not base:
            _logger.error('Falta configurar sensovader.ayco_rest_base_url')
            return None
        url = f"{base}/{path.lstrip('/')}"
        try:
            return requests.post(url, json=payload, headers=self._headers(), timeout=timeout)
        except requests.RequestException as e:
            _logger.exception('Error comunicándose con AYCO (%s): %s', url, e)
            return None

    def _send_obra(self, service):
        payload = {
            'codigo': service.name,
            'empresa': getattr(service.company_id, 'ayco_code', '') or '',
            'cliente': getattr(service.customer, 'codigo', '') or '',
            'nomclient': getattr(service.customer, 'name', '') or '',
            'dataentra': datetime.strftime(service.date, '%Y-%m-%d') if getattr(service, 'date', False) else '',
            'telefon': ', '.join([p for p in [getattr(service.customer, 'phone', '') or '', getattr(service.customer, 'mobile', '') or ''] if p]),
            'modelo': getattr(getattr(service, 'machine', None), 'modelo', '') or '',
            'serie': getattr(getattr(service, 'serie_id', None), 'name', '') or '',
            'mod_extern': '',
            'problema': getattr(service, 'service', '') or '',
            'observacio': ''
        }
        return self._rest_post('/obra', payload)

    def _send_service(self, service):
        tipo_trab = ''
        try:
            if service.service_type.id == self.env.ref('sensovader.registro_cero').id:
                tipo_trab = '1'
            elif service.service_type.id == self.env.ref('sensovader.registro_uno').id:
                tipo_trab = '2'
        except Exception:
            _logger.warning('No se pudieron resolver refs de tipo_trab; se enviará vacío.')
        payload = {
            'usuario': f"{service.create_uid.name} # {service.create_uid.login}",
            'empresa': getattr(service.company_id, 'ayco_code', '') or '',
            'codigo': service.name,
            'cliente': getattr(service.customer, 'codigo', '') or '',
            'fecha_ini': datetime.strftime(service.date, '%Y-%m-%d') if getattr(service, 'date', False) else '',
            'fecha_fin': datetime.strftime(service.date_end, '%Y-%m-%d') if getattr(service, 'date_end', False) else '',
            'urgente': '1' if getattr(service, 'is_urgent', False) else '0',
            'hora_ini': datetime.strftime(service.date, '%H:%M') if getattr(service, 'date', False) else '',
            'tec_aviso': getattr(getattr(service, 'tech_user_id', None), 'ayco_code', '') or '',
            'tec_dest': getattr(getattr(service, 'dest_technician_id', None), 'ayco_code', '') or '',
            'servi': getattr(service, 'service', '') or '',
            'tipo_trab': tipo_trab,
            'ruta': '33',
            'telefono': '0',
            'serie': getattr(getattr(service, 'serie_id', None), 'name', '') or '',
            'cliente_nombre': getattr(service.customer, 'name', '') or '',
            'cliente_nombre2': '',
            'cliente_direccion': getattr(service, 'street', '') or '',
            'cliente_codpost': getattr(service, 'zip', '') or '',
            'cliente_poblacion': getattr(service, 'city', '') or '',
            'cliente_provincia': getattr(getattr(service, 'state_id', None), 'name', '') or '',
            'cliente_pais': '',
            'cliente_ruta': '33',
            'cliente_cif': getattr(service.customer, 'vat', '') or '',
            'cliente_telefonos': ', '.join([p for p in [getattr(service.customer, 'phone', '') or '', getattr(service.customer, 'mobile', '') or ''] if p]),
            'compras_nombre': getattr(getattr(service, 'machine', None), 'name', ''),
            'env_cli': '3',
            'materiales': []
        }
        for material in getattr(service, 'material_ids', []):
            payload['materiales'].append({
                'articulo': getattr(getattr(material, 'product_id', None), 'default_code', '') or '',
                'definicion': getattr(material, 'description', '') or '',
                'unidades': getattr(material, 'qty', 0.0) or 0.0,
                'precio': getattr(material, 'price', 0.0) or 0.0,
                'dto': getattr(material, 'desc', 0.0) or 0.0
            })
        return self._rest_post('/servicio', payload)

    def _send_installation(self, service):
        tipo_trab = ''
        try:
            if service.service_type.id == self.env.ref('sensovader.registro_cero').id:
                tipo_trab = '1'
            elif service.service_type.id == self.env.ref('sensovader.registro_uno').id:
                tipo_trab = '2'
        except Exception:
            _logger.warning('No se pudieron resolver refs de tipo_trab; se enviará vacío.')
        payload = {
            'usuario': f"{service.create_uid.name} # {service.create_uid.login}",
            'empresa': getattr(service.company_id, 'ayco_code', '') or '',
            'codigo': service.name,
            'obra': '',
            'nombre': '',
            'cliente': getattr(service, 'customer', False) and getattr(service.customer, 'codigo', '') or '',
            'fecha_ini': datetime.strftime(service.date, '%Y-%m-%d') if getattr(service, 'date', False) else '',
            'fecha_fin': datetime.strftime(service.date_end, '%Y-%m-%d') if getattr(service, 'date_end', False) else '',
            'urgente': '1' if getattr(service, 'is_urgent', False) else '0',
            'hora_ini': datetime.strftime(service.date, '%H:%M') if getattr(service, 'date', False) else '',
            'tec_aviso': getattr(getattr(service, 'tech_user_id', None), 'ayco_code', '') or '',
            'tec_dest': getattr(getattr(service, 'dest_technician_id', None), 'ayco_code', '') or '',
            'servi': getattr(service, 'service', '') or '',
            'tipo_trab': tipo_trab,
            'ruta': '49',
            'telefono': '0',
            'serie': getattr(getattr(service, 'serie_id', None), 'name', '') or '',
            'cliente_nombre': getattr(service, 'customer', False) and getattr(service.customer, 'name', '') or '',
            'cliente_nombre2': '',
            'cliente_direccion': getattr(service, 'street', '') or '',
            'cliente_codpost': getattr(service, 'zip', '') or '',
            'cliente_poblacion': getattr(service, 'city', '') or '',
            'cliente_provincia': getattr(getattr(service, 'state_id', None), 'name', '') or '',
            'cliente_pais': '',
            'cliente_ruta': '49',
            'cliente_cif': getattr(service, 'customer', False) and getattr(service.customer, 'vat', '') or '',
            'cliente_telefonos': ', '.join([p for p in [getattr(service, 'customer', False) and getattr(service.customer, 'phone', '') or '', getattr(service, 'customer', False) and getattr(service.customer, 'mobile', '') or ''] if p]),
            'compras_nombre': getattr(getattr(service, 'machine', None), 'name', '')
        }
        return self._rest_post('/instalacion', payload)
