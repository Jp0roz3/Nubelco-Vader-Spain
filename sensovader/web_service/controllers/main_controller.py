# -*- coding: utf-8 -*-
from odoo.tools.safe_eval import safe_eval
from datetime import datetime
from odoo import http, _
from odoo.http import request, Response
from lxml import etree as ET
import logging

_logger = logging.getLogger(__name__)

class WSController(http.Controller):
    @http.route(['/ayco/Service.asmx'], type='http', methods=['POST'], auth="none", website=False, csrf=False)
    def ayco_service(self, **kw):
        # Kill-switch y flag para exponer endpoints
        icp = request.env['ir.config_parameter'].sudo()
        enabled = icp.get_param('sensovader.ayco_enabled', 'False') == 'True'
        expose  = icp.get_param('sensovader.ayco_expose_endpoints', 'False') == 'True'
        if not enabled or not expose:
            _logger.warning('Solicitud SOAP rechazada (enabled=%s, expose=%s)', enabled, expose)
            xml = request.env['ir.ui.view'].ref('sensovader.xml_error_template').render({'error': _('Integración deshabilitada')})
            return Response(response=xml, status=403, headers={'Content-Type': 'application/xml'})

        if not request.httprequest.data:
            xml = request.env['ir.ui.view'].ref('sensovader.xml_error_template').render({'error': _('Body vacío')})
            return Response(response=xml, status=400, headers={'Content-Type': 'application/xml'})

        xml_root = ET.fromstring(request.httprequest.data)
        if not ET.iselement(xml_root) or len(xml_root) == 0:
            xml = request.env['ir.ui.view'].ref('sensovader.xml_error_template').render({'error': _('XML inválido')})
            return Response(response=xml, status=400, headers={'Content-Type': 'application/xml'})

        namespaces = {'vad': 'http://vadersl.es/'}

        # _get_historico_maquina o get_historico_maquina
        function = xml_root.find('.//vad:_get_historico_maquina', namespaces)
        if function is None:
            function = xml_root.find('.//vad:get_historico_maquina', namespaces)
        if function is not None:
            xml_serie = function.find('.//vad:serie', namespaces)
            xml_fini  = function.find('.//vad:fecha_inicio', namespaces)
            xml_ffin  = function.find('.//vad:fecha_fin', namespaces)
            data = {
                'serie': xml_serie.text if xml_serie is not None else False,
                'fecha_inicio': xml_fini.text if xml_fini is not None else False,
                'fecha_fin': xml_ffin.text if xml_ffin is not None else False,
            }
            return self._get_historico_maquina(data)

        # consulta_articulos
        function = xml_root.find('.//vad:consulta_articulos', namespaces)
        if function is not None:
            xml_codigo = function.find('.//vad:codigo', namespaces)
            xml_nombre = function.find('.//vad:nombre', namespaces)
            data = {
                'codigo': xml_codigo.text if xml_codigo is not None else False,
                'nombre': xml_nombre.text if xml_nombre is not None else False,
            }
            return self._consulta_articulos(data)

        # get_historico_articulos
        function = xml_root.find('.//vad:get_historico_articulos', namespaces)
        if function is not None:
            xml_serie = function.find('.//vad:serie', namespaces)
            xml_fini  = function.find('.//vad:fecha_inicio', namespaces)
            xml_ffin  = function.find('.//vad:fecha_fin', namespaces)
            data = {
                'serie': xml_serie.text if xml_serie is not None else False,
                'fecha_inicio': xml_fini.text if xml_fini is not None else False,
                'fecha_fin': xml_ffin.text if xml_ffin is not None else False,
            }
            return self._get_historico_articulos(data)

        # get_datos_cliente
        function = xml_root.find('.//vad:get_datos_cliente', namespaces)
        if function is not None:
            xml_serie = function.find('.//vad:serie', namespaces)
            data = {'serie': xml_serie.text if xml_serie is not None else False}
            return self._get_datos_cliente(data)

        # set_parte_obras
        function = xml_root.find('.//vad:set_parte_obras', namespaces)
        if function is not None:
            xml_tecnico = function.find('.//vad:tecnico', namespaces)
            xml_nombre  = function.find('.//vad:nombre', namespaces)
            xml_fecha   = function.find('.//vad:fecha', namespaces)
            data = {
                'tecnico': xml_tecnico.text if xml_tecnico is not None else False,
                'nombre': xml_nombre.text if xml_nombre is not None else False,
                'fecha': xml_fecha.text if xml_fecha is not None else False,
                'horas': [],
            }
            parte_horas = function.find('.//vad:horas', namespaces)
            if parte_horas is not None:
                for m_el in parte_horas.findall('.//vad:Hora', namespaces):
                    d = {
                        'codigo': (m_el.find('.//vad:Codigo', namespaces).text if m_el.find('.//vad:Codigo', namespaces) is not None else False),
                        'hora_ini': (m_el.find('.//vad:Hora_ini', namespaces).text if m_el.find('.//vad:Hora_ini', namespaces) is not None else False),
                        'Hora_fin': (m_el.find('.//vad:Hora_fin', namespaces).text if m_el.find('.//vad:Hora_fin', namespaces) is not None else False),
                        'fecha': (m_el.find('.//vad:Fecha', namespaces).text if m_el.find('.//vad:Fecha', namespaces) is not None else False),
                        'diferencia': (m_el.find('.//vad:Diferencia', namespaces).text if m_el.find('.//vad:Diferencia', namespaces) is not None else False),
                        'tipo': (m_el.find('.//vad:Tipo', namespaces).text if m_el.find('.//vad:Tipo', namespaces) is not None else False),
                        'dietas': (m_el.find('.//vad:Dietas', namespaces).text if m_el.find('.//vad:Dietas', namespaces) is not None else False),
                    }
                    data['horas'].append(d)
            return self._set_parte_obras(data)

        # set_materiales_servicio
        function = xml_root.find('.//vad:set_materiales_servicio', namespaces)
        if function is not None:
            def _get(tag):
                el = function.find(f'.//vad:{tag}', namespaces)
                return el.text if el is not None else False
            data = {
                'codigo': _get('codigo'),
                'solucio': _get('solucio'),
                'facturable': _get('facturable'),
                'acabado': _get('acabado'),
                'horas_totales': _get('horas_totales'),
                'tecnico': _get('tecnico'),
                'cliente': _get('cliente'),
                'fecha': _get('fecha'),
                'serie': _get('serie'),
                'materiales': [],
            }
            materiales = function.find('.//vad:materiales', namespaces)
            if materiales is not None:
                for m in materiales.findall('.//vad:Material', namespaces):
                    data['materiales'].append({
                        'articulo': (m.find('.//vad:Articulo', namespaces).text if m.find('.//vad:Articulo', namespaces) is not None else False),
                        'definicion': (m.find('.//vad:Definicion', namespaces).text if m.find('.//vad:Definicion', namespaces) is not None else False),
                        'serie': (m.find('.//vad:Serie', namespaces).text if m.find('.//vad:Serie', namespaces) is not None else False),
                        'unidades': (m.find('.//vad:Unidades', namespaces).text if m.find('.//vad:Unidades', namespaces) is not None else False),
                        'precio': (m.find('.//vad:Precio', namespaces).text if m.find('.//vad:Precio', namespaces) is not None else False),
                    })
            return self._set_materiales_servicio(data)

        # Sin coincidencias
        return self._error_response(error="The endpoint doesn't exist.")

    # --------------- Handlers ----------------
    def _set_materiales_servicio(self, *args):
        if args:
            args = args[0]
            if 'codigo' not in args:
                return self._error_response(error="Codigo is required.")
            service_cls = request.env['sensovader.servicio'].sudo()
            product_cls = request.env['product.product'].sudo()
            service = service_cls.search([('name', '=', str(args['codigo']).strip())], limit=1)
            if service:
                update_dict = {
                    'is_generate_invoice': args.get('facturable') == 'True',
                    'solution': (args.get('solucio') or '').strip(),
                    'state': 'done' if safe_eval(args.get('acabado', 'False')) else 'sent',
                    'total_hours': float(args.get('horas_totales') or 0.0),
                    'dest_technician_id': request.env['hr.employee'].sudo().search([('ayco_code', '=', args.get('tecnico'))], limit=1).id or False,
                    'date_end': datetime.strptime(args.get('fecha'), '%d-%m-%Y') if args.get('fecha') else False,
                    'material_out_ids': [],
                    'date_received': datetime.now()
                }
                for m in args.get('materiales', []):
                    product = product_cls.search([('default_code', '=', (m.get('articulo') or '').strip()), ('company_id', 'in', [1, False])], limit=1) or False
                    update_dict['material_out_ids'].append((0, 0, {
                        'product_id': product.id if product else False,
                        'description': m.get('definicion'),
                        'qty': float(m.get('unidades') or 0.0),
                        'price': float(m.get('precio') or 0.0),
                        'desc': 0.00,
                        'company_id': service.company_id.id if service.company_id else False,
                        'service_id': service.id,
                    }))
                updated = service.write(update_dict)
                if updated:
                    self._send_email_receptores(service_id=service, extra_subject='(Materiales)', extra_text='(Materiales)')
                xml = request.env.ref('sensovader.set_materials_service').render({'result': updated, 'msg': f"{len(update_dict['material_out_ids'])} insertados correctamente"})
                return self._xml_response(xml=xml)
            else:
                return self._error_response(error=f"Service ({str(args.get('codigo')).strip()}) not found.")
        return self._error_response(error="Check endpoint's arguments.")

    def _set_parte_obras(self, *args):
        if args:
            args = args[0]
            tecnico = False
            horas = 0
            service_model = request.env['sensovader.servicio'].sudo()
            service_list = []
            if args.get('tecnico'):
                tecnico = request.env['hr.employee'].sudo().search([('ayco_code', '=', args['tecnico'].strip())], limit=1).id or False
            for hora in args.get('horas', []):
                service = service_model.search([('name', '=', (hora.get('codigo') or '').strip())], limit=1)
                if service:
                    service_list.append(service)
                fecha = False
                dif = (hora.get('diferencia') or '').strip() or 0
                tipo = (hora.get('tipo') or '').strip().upper()
                dietas = (hora.get('dietas') or '').strip() or 0
                hora_ini = (hora.get('hora_ini') or '').strip()
                hora_fin = (hora.get('Hora_fin') or '').strip()
                if hora_ini:
                    h, m = hora_ini.split(':')
                    hora_ini = float(h) + float(m)/60.0
                if hora_fin:
                    h, m = hora_fin.split(':')
                    hora_fin = float(h) + float(m)/60.0
                if hora.get('fecha'):
                    fecha = datetime.strptime(args.get('fecha').strip(), '%d-%m-%Y').date()
                service.hour_ids = [(0, 0, {
                    'type': tipo,
                    'technician_id': tecnico,
                    'date': fecha,
                    'hour_start': hora_ini,
                    'hour_end': hora_fin,
                    'hours': dif,
                    'extra_hours': dietas,
                })]
                horas += 1
            if horas:
                try:
                    xml = request.env.ref('sensovader.set_parte_horas').render({'result': True, 'msg': f'{horas} insertados correctamente'})
                except Exception as e:
                    xml = request.env.ref('sensovader.set_parte_horas').render({'result': False, 'msg': str(e)})
                for s in service_list:
                    self._send_email_receptores(service_id=s, extra_subject='(Parte de horas)', extra_text='(Parte de horas)')
                return self._xml_response(xml=xml)
        return self._error_response(error="Check endpoint's arguments.")

    def _get_historico_articulos(self, *args):
        if args:
            args = args[0]
            if 'serie' not in args or not args['serie']:
                return self._error_response(error="Serie is required.")
            service_cls = request.env['sensovader.servicio']
            domain = [('serie_id.name', '=', str(args['serie']).strip())]
            if args.get('fecha_inicio'):
                try:
                    dt = datetime.strptime(args['fecha_inicio'].strip(), '%d-%m-%Y')
                    domain.append(('date', '>=', f'{dt.year}-{dt.month}-{dt.day} 00:00:00'))
                except Exception:
                    return self._error_response(error="Date format incorrect.")
            if args.get('fecha_fin'):
                try:
                    dt = datetime.strptime(args['fecha_fin'].strip(), '%d-%m-%Y')
                    domain.append(('date', '<=', f'{dt.year}-{dt.month}-{dt.day} 23:59:00'))
                except Exception:
                    return self._error_response(error="Date format incorrect.")
            service_ids = service_cls.sudo().search(domain)
            material_ids = request.env['service.materials'].sudo()
            material_out_ids = request.env['service.materials.out'].sudo()
            for service in service_ids:
                if ((service.state in ('draft', 'sent') and service.material_ids) or (not service.material_out_ids and service.material_ids)):
                    material_ids += service.sudo().mapped('material_ids')
                elif service.material_out_ids:
                    material_out_ids += service.sudo().mapped('material_out_ids')
            try:
                xml = request.env.ref('sensovader.xml_machine_art_history').render({'material_ids': material_ids, 'material_out_ids': material_out_ids})
            except Exception as e:
                return self._error_response(error=str(e))
            return self._xml_response(xml=xml)
        return self._error_response(error="Check endpoint's arguments.")

    def _get_datos_cliente(self, *args):
        if args:
            args = args[0]
            if 'serie' in args and args['serie']:
                machine = request.env['machine.sheet'].sudo().search([('serie_id.name', '=', args['serie'].strip())], limit=1)
                if not machine:
                    return self._error_response(error="Serie doesn't exist.")
                try:
                    return self._xml_response(xml=request.env.ref('sensovader.xml_machine').render({'machine_id': machine}))
                except Exception as e:
                    return self._error_response(error=str(e))
            return self._error_response(error="Serie is required.")
        return self._error_response(error="Check endpoint's arguments.")

    def _consulta_articulos(self, *args):
        if args:
            args = args[0]
            codigo = ''
            name = ''
            domain = [('company_id', '=', 1), ('company_id', '=', False)]
            if args.get('codigo'):
                codigo = args['codigo'].strip()
            if args.get('nombre'):
                name = args['nombre'].strip()
            if codigo:
                domain.append(('default_code', '=', codigo))
            if name:
                domain.append(('name', '=', name))
            try:
                products = request.env['product.product'].sudo().search(domain)
                return self._xml_response(xml=request.env.ref('sensovader.xml_articulos').render({'product_ids': products}))
            except Exception as e:
                return self._error_response(error=str(e))
        return self._error_response(error="Check endpoint's arguments.")

    # --------------- Utilidades de respuesta ---------------
    def _send_email_receptores(self, service_id, extra_subject="", extra_text=""):
        partner_ids = request.env.ref('sensovader.sensovader_receptor_servicio').sudo().users.mapped('partner_id').ids
        followers = request.env['mail.followers'].sudo().search([('res_model', '=', 'sensovader.servicio'), ('res_id', '=', service_id.id)]).mapped('partner_id').ids
        recipients = list(set(followers + partner_ids))
        service_id.message_post(
            partner_ids=recipients,
            subject='Servicio recibido desde Ayco {}'.format(extra_subject),
            body="Servicio con código {cod} recibido desde Ayco. {extra_text}".format(cod=service_id.name, extra_text=extra_text),
        )

    def _error_response(self, error=''):
        xml = request.env.ref('sensovader.xml_error_template').render({'error': error})
        return Response(response=xml, status=200, headers={'Accept': 'application/xml', 'Content-Type': 'application/xml'})

    def _xml_response(self, xml):
        return Response(response=xml, status=200, headers={'Accept': 'application/xml', 'Content-Type': 'application/xml'})
