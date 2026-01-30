# -*- coding: utf-8 -*-
import base64, csv, io, re
from typing import Optional

def link_services_to_orders(env, company_id: Optional[int] = None, limit: Optional[int] = None):
    sol_obj = env['sale.order.line']
    aml_obj = env['account.move.line']
    service_obj = env['sensovader.servicio']
    domain = [('sale_ids', '=', False)]
    if company_id:
        domain.append(('company_id', '=', company_id))
    services = service_obj.search(domain, limit=limit)
    pending, no_relation = {}, service_obj.browse([])
    for service in services:
        sol_domain = [('name', 'ilike', service.name), ('display_type', '!=', False)]
        if company_id:
            sol_domain.append(('order_id.company_id', '=', company_id))
        sol = sol_obj.search(sol_domain)
        if sol:
            names = '
'.join(sol.mapped('name') or [])
            if re.findall(rf'\b{re.escape(service.name.strip())}\b', names):
                pending.setdefault(service, env['sale.order'].browse())
                pending[service] = sol.mapped('order_id')
        if not sol:
            aml_domain = [('name', 'ilike', service.name), ('display_type', '!=', False)]
            if company_id:
                aml_domain.append(('move_id.company_id', '=', company_id))
            aml = aml_obj.search(aml_domain)
            if aml:
                names = '
'.join(aml.mapped('name') or [])
                if re.findall(rf'\b{re.escape(service.name.strip())}\b', names):
                    pending.setdefault(service, env['sale.order'].browse())
                    pending[service] = aml.sale_line_ids.mapped('order_id')
        if not sol and not pending.get(service):
            no_relation |= service
    good, bad = service_obj.browse([]), service_obj.browse([])
    for service, orders in pending.items():
        names = '
'.join(orders.mapped('order_line.name') or [])
        if re.findall(rf'\b{re.escape(service.name.strip())}\b', names):
            service.sale_ids = [(6, 0, orders.ids)]
            good |= service
        else:
            service.sale_ids = [(5, 0, 0)]
            bad |= service
    return {'total': len(services), 'linked': len(good), 'unlinked': len(bad) + len(no_relation)}


def _read_csv_from_attachment(env, attachment_id: int):
    att = env['ir.attachment'].browse(attachment_id)
    if not att or not att.exists():
        raise ValueError('El attachment especificado no existe')
    data = base64.b64decode(att.datas or b'')
    return io.StringIO(data.decode('utf-8'))


def import_materials_from_csv(env, csv_path: Optional[str] = None, attachment_id: Optional[int] = None,
                              only_done: bool = True, dry_run: bool = False):
    service_obj = env['sensovader.servicio']
    product_obj = env['product.product']
    sm_obj = env['service.materials']
    if attachment_id:
        stream = _read_csv_from_attachment(env, attachment_id)
    elif csv_path:
        stream = open(csv_path, 'r', encoding='utf-8')
    else:
        raise ValueError('Proporcione csv_path o attachment_id')
    reader, vals_list, processed = csv.DictReader(stream), [], 0
    for row in reader:
        processed += 1
        code = (row.get('codigo_servicio') or '').strip()
        if not code: continue
        service = service_obj.search([('name', '=', code)], limit=1)
        if not service: continue
        if only_done and getattr(service, 'state', '') != 'done':
            continue
        default_code = (row.get('articulo') or '').strip() or False
        product = default_code and product_obj.search([('default_code', '=', default_code)], limit=1) or product_obj.browse()
        qty = float(row.get('unidades') or 0.0)
        if service.material_ids.filtered_domain([
            ('service_id', '=', getattr(service, 'service_id', service).id if hasattr(service, 'service_id') else service.id),
            ('product_id', '=', product.id),
            ('qty', '=', qty),
        ]):
            continue
        vals_list.append({
            'service_id': getattr(service, 'service_id', service).id if hasattr(service, 'service_id') else service.id,
            'product_id': product.id or False,
            'description': (row.get('definicion') or '').strip() or False,
            'qty': qty,
        })
    if not dry_run and vals_list:
        sm_obj.create(vals_list)
    return {'processed_rows': processed, 'created': 0 if dry_run else len(vals_list)}
