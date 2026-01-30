# -*- coding: utf-8 -*-
# Cliente AYCO (REST + SOAP) para Odoo v18.
# - Respeta el kill-switch `sensovader.ayco_enabled`: si está False, no llama y retorna None.
# - Usa ir.config_parameter: sensovader.ayco_rest_base_url / sensovader.ayco_rest_api_key / sensovader.ayco_soap_wsdl_url
# Endpoints REST esperados: /servicio, /instalacion, /obra.
# Operaciones SOAP esperadas: get_datos_cliente, get_historico_maquina, _get_historico_maquina, get_historico_articulos, set_materiales_servicio, set_parte_obras.

import json
import logging
from odoo import api, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    import requests
except Exception:  # pragma: no cover
    requests = None


class AycoClient(models.AbstractModel):
    _name = 'sensovader.ayco_client'
    _description = 'Cliente de integración AYCO (REST + SOAP)'

    # -------------------- Parámetros --------------------
    def _enabled(self) -> bool:
        ICP = self.env['ir.config_parameter'].sudo()
        return ICP.get_param('sensovader.ayco_enabled', 'False') == 'True'

    def _rest_base(self) -> str:
        return (self.env['ir.config_parameter'].sudo().get_param('sensovader.ayco_rest_base_url') or '').rstrip('/')

    def _rest_headers(self) -> dict:
        key = self.env['ir.config_parameter'].sudo().get_param('sensovader.ayco_rest_api_key') or ''
        headers = {
            'Content-Type': 'application/json',
            'Accept': '*/*',
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'User-Agent': 'Odoo/18.0 (AYCO Integration)'
        }
        if key:
            headers['X-API-KEY'] = key
        return headers

    def _soap_wsdl(self) -> str:
        return self.env['ir.config_parameter'].sudo().get_param('sensovader.ayco_soap_wsdl_url') or ''

    # -------------------- Guardias --------------------
    def _guard(self, desc: str) -> bool:
        if not self._enabled():
            _logger.warning('AYCO deshabilitado: se omitió %s.', desc)
            return False
        if requests is None:
            _logger.error('Librería requests no disponible; no se puede invocar %s.', desc)
            raise UserError(_('No está disponible la librería requests en este entorno.'))
        return True

    # -------------------- REST genérico --------------------
    def rest_post(self, path: str, payload: dict, timeout: float = 15.0):
        if not self._guard(f'REST POST {path}'):
            return None
        base = self._rest_base()
        if not base:
            raise UserError(_('Falta configurar "sensovader.ayco_rest_base_url".'))
        url = f"{base}/{path.lstrip('/')}"
        try:
            resp = requests.post(url, data=json.dumps(payload), headers=self._rest_headers(), timeout=timeout)
            try:
                body = resp.json()
            except Exception:
                body = resp.text
            return resp.status_code, body
        except Exception as e:  # pragma: no cover
            _logger.exception('Error llamando AYCO REST %s: %s', url, e)
            raise UserError(_('No fue posible comunicarse con AYCO (REST).'))

    def crear_servicio(self, payload: dict):
        return self.rest_post('/servicio', payload)

    def crear_instalacion(self, payload: dict):
        return self.rest_post('/instalacion', payload)

    def crear_obra(self, payload: dict):
        return self.rest_post('/obra', payload)

    # -------------------- SOAP simple --------------------
    def soap_call(self, action: str, body_xml: str, timeout: float = 15.0):
        if not self._guard(f'SOAP {action}'):
            return None
        wsdl = self._soap_wsdl()
        service_url = wsdl.split('?')[0] if wsdl else ''
        if not service_url:
            raise UserError(_('Falta configurar la URL del servicio SOAP de AYCO.'))

        envelope = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:vad="http://vadersl.es/">'
            '<soapenv:Header/>'
            '<soapenv:Body>'
            f"{body_xml}"
            '</soapenv:Body>'
            '</soapenv:Envelope>'
        )
        headers = {
            'Content-Type': 'text/xml; charset=utf-8',
            'SOAPAction': f'http://vadersl.es/{action}',
        }
        try:
            resp = requests.post(service_url, data=envelope.encode('utf-8'), headers=headers, timeout=timeout)
            return resp.status_code, resp.text
        except Exception as e:  # pragma: no cover
            _logger.exception('Error llamando AYCO SOAP %s: %s', action, e)
            raise UserError(_('No fue posible comunicarse con AYCO (SOAP).'))

    def get_datos_cliente(self, serie: str):
        body = f"<vad:get_datos_cliente><vad:serie>{serie}</vad:serie></vad:get_datos_cliente>"
        return self.soap_call('get_datos_cliente', body)

    def get_historico_maquina(self, serie: str, fecha_ini: str = '', fecha_fin: str = ''):
        body = (
            f"<vad:get_historico_maquina>"
            f"<vad:serie>{serie}</vad:serie>"
            f"<vad:fecha_inicio>{fecha_ini}</vad:fecha_inicio>"
            f"<vad:fecha_fin>{fecha_fin}</vad:fecha_fin>"
            f"</vad:get_historico_maquina>"
        )
        return self.soap_call('get_historico_maquina', body)
