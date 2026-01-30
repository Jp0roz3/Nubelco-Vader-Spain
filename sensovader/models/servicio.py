
# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class SensovaderServicioBase(models.Model):
    """Clase padre de todos los servicios"""
    _name = 'sensovader.general.service'
    _description = 'Sensovader plantilla de servicio'

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('sent', 'Enviado a Ayco'),
        ('done', 'Acabado'),
    ], string='Estado', default='draft', copy=False)

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, readonly=True)
    name = fields.Char(string='Nombre', default=_('New'), copy=False)
    machine = fields.Many2one('machine.sheet', string='Máquina')
    date = fields.Datetime(default=lambda self: fields.Datetime.now(), string='Fecha Entrada')
    date_end = fields.Datetime(default=False, string='Fecha Destino')

    service_type = fields.Many2one(
        'sensovader.tipo.servicio',
        string='Tipo de servicio',
        default=lambda self: self.env.ref('sensovader.registro_uno').id
        if self.env.ref('sensovader.registro_uno', raise_if_not_found=False) else False,
    )

    dest_technician_id = fields.Many2one(
        'hr.employee',
        string='Técnico Destino',
        domain=lambda self: [('job_id', '=', self.env.ref('sensovader.job_technician').id)]
        if self.env.ref('sensovader.job_technician', raise_if_not_found=False) else [],
    )

    tech_user_id = fields.Many2one('res.users', string='Informador', default=lambda self: self.env.user.id)

    customer = fields.Many2one('res.partner', string='Cliente', required=True, domain=[('parent_id', '=', False)])
    customer_address = fields.Many2one('res.partner', string='Dirección')

    street = fields.Char(string='Calle', related='customer_address.street')
    street2 = fields.Char(string='Segunda Calle', related='customer_address.street2')
    city = fields.Char(string='Ciudad', related='customer_address.city')
    zip = fields.Char(string='C.P.', related='customer_address.zip')

    # ⚠️ Odoo estándar usa res.partner.zip (Char). res.partner.zip_id no existe por defecto.
    # Por eso esta línea rompe el registro con KeyError en Odoo 18.
    # zip_id = fields.Many2one('res.city.zip', string='C.P', related='customer_address.zip_id')

    state_id = fields.Many2one('res.country.state', string='Provincia', related='customer_address.state_id')
    country_id = fields.Many2one('res.country', string='País', related='customer_address.country_id')

    is_urgent = fields.Boolean(string='Urgente')
    cobrado = fields.Boolean(string='Cobrado')
    cobrado_tec = fields.Boolean(string='Cobrado Tec')
    total_hours = fields.Float('Horas Totales')
    service = fields.Text('Servicio')
    solution = fields.Text('Solución')
    installation_number = fields.Char(string='Instalación')
    serie_id = fields.Many2one('machine.serie', string='Serie')

    material_ids = fields.One2many('service.materials', 'service_id', string='Mat. enviados')
    material_out_ids = fields.One2many('service.materials.out', 'service_id', string='Materiales')
    hour_ids = fields.One2many('service.tech.hours', 'service_id', string='Parte Horas', copy=False)

    is_generate_invoice = fields.Boolean(string='Facturable', default=True)
    is_machine_guarantee = fields.Boolean(
        string='En garantía',
        default=False,
        compute='_compute_guarantee',
        help='Máquina en Garantía al momento de registrar el servicio.',
    )

    is_installation = fields.Boolean(string='Instalación', default=False)
    is_obra = fields.Boolean(string='Obra', default=False)
    is_service = fields.Boolean(string='Servicio', default=True)

    sale_count = fields.Integer('Pedidos', compute='_compute_sale_count')
    sale_ids = fields.Many2many(
        'sale.order',
        string='Pedidos',
        relation='service_sale_rel',
        column1='service_id',
        column2='sale_id',
        copy=False,
    )

    active = fields.Boolean(string='Activo', default=True)
    date_sent = fields.Datetime('Fecha enviado')
    date_received = fields.Datetime('Fecha recibido')
    date_diff = fields.Float('Diferencia', compute='_compute_date_diff', store=True)

    @api.depends('date_sent', 'date_received')
    def _compute_date_diff(self):
        for rec in self:
            if rec.date_sent and rec.date_received:
                # total_seconds incluye días, no solo "seconds"
                rec.date_diff = (rec.date_received - rec.date_sent).total_seconds() / 3600.0
            else:
                rec.date_diff = 0.0

    def onchange_type(self):
        # legacy helper, kept for compatibility with views
        if self.is_installation:
            self.is_obra = False
            self.is_service = False
        if self.is_obra:
            self.is_installation = False
            self.is_service = False
        if self.is_service:
            self.is_installation = False
            self.is_obra = False

    @api.depends('sale_ids')
    def _compute_sale_count(self):
        for service in self:
            service.sale_count = len(service.sale_ids)

    @api.depends('machine', 'machine.guarantee_ids')
    def _compute_guarantee(self):
        for service in self:
            service.is_machine_guarantee = service.get_is_machine_guarantee()

    def get_is_machine_guarantee(self, machine=False):
        real_machine = self.machine or machine
        if real_machine and real_machine.guarantee_ids:
            check = real_machine.guarantee_ids.search([
                ('machine_sheet_id', '=', real_machine.id),
                ('guarantee_date', '<=', fields.Date.today()),
                ('guarantee_date_end', '>=', fields.Date.today()),
            ], limit=1)
            return bool(check)
        return False

    def _generate_service_sequence(self):
        return self.env['ir.sequence'].with_context(
            {'force_company': self.env.company.id}
        ).next_by_code('sensovader.service')

    def action_view_sale_ids(self):
        tree_view_id = self.env.ref('sale.view_quotation_tree_with_onboarding').id
        form_view_id = self.env.ref('sale.view_order_form').id
        return {
            'name': 'Pedidos del servicio',
            'view_mode': 'tree,form',
            'res_model': 'sale.order',
            'views': [(tree_view_id, 'tree'), (form_view_id, 'form')],
            'type': 'ir.actions.act_window',
            'context': self._context,
            'domain': [('id', 'in', self.sale_ids.ids)],
            'target': 'current',
        }

    def update_sale_order(self):
        self.ensure_one()
        sale = self.sale_ids
        if not sale:
            return self.create_sale_order()

        # si hay varios sale_ids, esta lógica asume 1; deja igual como venía tu módulo
        # (si necesitas multi, lo ajustamos luego)
        if sale.state == 'sale':
            raise ValidationError('No es posible actualizar un pedido que fue confirmado.')
        if getattr(sale, 'invoice_count', 0) > 0:
            raise ValidationError('No es posible actualizar un pedido que fue facturado.')

        iva = self.env['account.tax'].search([
            ('name', 'ilike', '21%'),
            ('type_tax_use', '=', 'sale'),
            ('company_id', '=', self.company_id.id),
        ], limit=1)

        order_lines = [(5, 0, 0)]
        if self.solution:
            order_lines.append((0, 0, {
                'display_type': 'line_note',
                'name': self.solution,
                'price_unit': 0.0,
                'product_uom_qty': 0.0,
            }))

        for m in self.material_out_ids:
            if not m.product_id:
                raise ValidationError(f"Material '{m.description}' no tiene producto definido.")
            order_lines.append((0, 0, {
                'name': m.description or m.product_id.display_name,
                'product_id': m.product_id.id,
                'product_uom_qty': m.qty or 0.0,
                'price_unit': m.price or 0.0,
                'discount': m.desc or 0.0,
                'tax_id': [(4, iva.id)] if iva else False,
            }))

        sale.order_line = order_lines
        return self.action_view_sale_ids()

    def create_sale_order(self):
        self.ensure_one()

        iva = self.env['account.tax'].search([
            ('name', 'ilike', '21%'),
            ('type_tax_use', '=', 'sale'),
            ('company_id', '=', self.company_id.id),
        ], limit=1)

        sale_dict = {
            'partner_id': self.customer.id,
            'payment_term_id': self.customer.property_payment_term_id.id if self.customer.property_payment_term_id else False,
            'payment_mode_id': self.customer.customer_payment_mode_id.id if getattr(self.customer, 'customer_payment_mode_id', False) else False,
            'fiscal_position_id': self.customer.property_account_position_id.id if self.customer.property_account_position_id else False,
            # Evita reventar si el campo no existe en tu sale.order (depende de otros módulos)
            'texto_cliente': getattr(self.customer, 'notas_documento', False),
            'date_order': fields.Datetime.now(),
            'order_line': [],
        }

        if self.solution:
            sale_dict['order_line'].append((0, 0, {
                'display_type': 'line_note',
                'name': self.solution,
                'price_unit': 0.0,
                'product_uom_qty': 0.0,
            }))

        material_ids = self.material_ids if self.state != 'done' else self.material_out_ids
        for m in material_ids:
            if not m.product_id:
                raise ValidationError(f"Material '{m.description}' no tiene producto definido.")
            sale_dict['order_line'].append((0, 0, {
                'name': m.description or m.product_id.display_name,
                'product_id': m.product_id.id,
                'product_uom_qty': m.qty or 0.0,
                'price_unit': m.price or 0.0,
                'discount': m.desc or 0.0,
                'tax_id': [(4, iva.id)] if iva else False,
            }))

        created = self.env['sale.order'].create(sale_dict)
        if created:
            self.sale_ids = [(4, created.id)]
        return self.action_view_sale_ids()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or str(vals.get('name')).lower() == 'new':
                vals['name'] = self._generate_service_sequence()
        records = super().create(vals_list)

        # Si existe el modelo de sincronización, crea un registro (mantenido como venía)
        for created in records:
            if 'ayco.sync' in self.env:
                self.env['ayco.sync'].sudo().create({'state': 'to_do', 'service_id': created.id})
        return records

    @api.onchange('customer')
    def _onchange_customer(self):
        if self.customer:
            self.customer_address = self.customer

    @api.onchange('customer_address')
    def _onchange_customer_address(self):
        # related fields handle address data
        pass

    @api.onchange('machine')
    def _onchange_machine(self):
        if self.machine:
            self.serie_id = self.machine.serie_id
            self.customer = self.machine.last_customer
            self.is_machine_guarantee = self.get_is_machine_guarantee(machine=self.machine)

    @api.onchange('serie_id')
    def _onchange_serie_id(self):
        if self.serie_id:
            self.machine = self.serie_id.machine_sheet_id
            if self.machine:
                self.customer = self.machine.last_customer


class SensovaderServicio(models.Model):
    _name = 'sensovader.servicio'
    _description = 'Sensovader Servicio'
    _inherits = {'sensovader.general.service': 'service_id'}
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc'

    service_id = fields.Many2one(
        'sensovader.general.service',
        string='Servicio',
        auto_join=True,
        ondelete='cascade',
        required=True,
        index=True,
    )
    service_parent_id = fields.Many2one(
        'sensovader.servicio',
        string='Servicio primario',
        index=True,
        ondelete='cascade',
        check_company=True,
    )
    sub_service_ids = fields.One2many(
        'sensovader.servicio',
        'service_parent_id',
        string='Sub Servicios',
        check_company=True,
    )
    workshop_parent_id = fields.Many2one(
        'sensovader.workshop',
        string='Obras Taller',
        index=True,
        check_company=True,
    )
    sub_workshop_ids = fields.One2many(
        'sensovader.workshop',
        'workshop_parent_id',
        string='Obras Taller',
        check_company=True,
    )

    @api.onchange('machine')
    def onchange_machine(self):
        return self.service_id._onchange_machine()

    @api.onchange('customer')
    def onchange_customer(self):
        return self.service_id._onchange_customer()

    @api.onchange('customer_address')
    def onchange_customer_address(self):
        return self.service_id._onchange_customer_address()

    @api.onchange('serie_id')
    def onchange_serie_id(self):
        return self.service_id._onchange_serie_id()

    @api.onchange('is_installation', 'is_obra', 'is_service')
    def onchange_type(self):
        return self.service_id.onchange_type()

    def action_view_sale_ids(self):
        return self.service_id.action_view_sale_ids()

    def create_sale_order(self):
        return self.service_id.create_sale_order()

    def update_sale_order(self):
        return self.service_id.update_sale_order()

    def unlink(self):
        for s in self:
            if s.service_id:
                s.service_id.unlink()
        return super().unlink()


class SensovaderWorkshop(models.Model):
    _name = 'sensovader.workshop'
    _description = 'Sensovader Trabajos en las instalaciones (Talleres)'
    _inherits = {'sensovader.general.service': 'service_id'}
    _order = 'date desc'

    service_id = fields.Many2one(
        'sensovader.general.service',
        string='Servicio',
        auto_join=True,
        ondelete='cascade',
        index=True,
        required=True,
    )
    workshop_parent_id = fields.Many2one(
        'sensovader.workshop',
        string='Obras Taller',
        index=True,
        ondelete='cascade',
        check_company=True,
    )
    sub_workshop_ids = fields.One2many(
        'sensovader.workshop',
        'workshop_parent_id',
        string='Obras Taller',
        check_company=True,
    )
    service_parent_id = fields.Many2one(
        'sensovader.servicio',
        string='Servicio primario',
        index=True,
        ondelete='cascade',
        check_company=True,
    )
    sub_service_ids = fields.One2many(
        'sensovader.servicio',
        'service_parent_id',
        string='Sub Servicios',
        check_company=True,
    )

    @api.onchange('machine')
    def onchange_machine(self):
        return self.service_id._onchange_machine()

    @api.onchange('customer')
    def onchange_customer(self):
        return self.service_id._onchange_customer()

    @api.onchange('customer_address')
    def onchange_customer_address(self):
        return self.service_id._onchange_customer_address()

    @api.onchange('serie_id')
    def onchange_serie_id(self):
        return self.service_id._onchange_serie_id()

    def unlink(self):
        for s in self:
            if s.service_id:
                s.service_id.unlink()
        return super().unlink()


class ServiceMaterials(models.Model):
    _name = 'service.materials'
    _description = 'Material enviado'

    product_id = fields.Many2one('product.product', string='Producto')
    description = fields.Text(string='Descripción')
    qty = fields.Float(string='Unidades', default=1.0)
    price = fields.Float(string='Precio', digits='Product Price')
    desc = fields.Float(string='Dto.', digits='Product Price', default=0.0)
    uom_id = fields.Many2one(
        'uom.uom',
        string='UM',
        groups='uom.group_uom',
        domain="[('category_id', '=', product_uom_category_id)]"
    )
    amount_total = fields.Float(string='Total', digits='Product Price', store=True, compute='_compute_amount_total')
    product_uom_category_id = fields.Many2one(related='product_id.uom_id.category_id', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')
    service_id = fields.Many2one('sensovader.general.service', string='Servicio')

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            description = self.product_id.display_name or ''
            if self.product_id.description_sale:
                description += '\n' + self.product_id.description_sale

            price = (
                getattr(self.product_id, 'lst_price', False)
                or getattr(self.product_id, 'list_price', False)
                or self.product_id.product_tmpl_id.list_price
            )
            self.uom_id = self.product_id.uom_id
            self.price = price
            self.description = description

    @api.depends('qty', 'price', 'desc')
    def _compute_amount_total(self):
        for line in self:
            line.amount_total = (line.qty * line.price) - line.desc


class ServiceMaterialsOut(models.Model):
    _name = 'service.materials.out'
    _inherit = 'service.materials'
    _description = 'Material recibido'


class ParteHoras(models.Model):
    _name = 'service.tech.hours'
    _description = 'Parte de horas'

    service_id = fields.Many2one('sensovader.general.service', string='Servicio')
    technician_id = fields.Many2one(
        'hr.employee',
        string='Técnico',
        domain=lambda self: [('job_id', '=', self.env.ref('sensovader.job_technician').id)]
        if self.env.ref('sensovader.job_technician', raise_if_not_found=False) else []
    )
    date = fields.Datetime(default=lambda self: fields.Datetime.now(), string='Fecha')
    hour_start = fields.Float('Hora inicio', default=0.0)
    hour_end = fields.Float('Hora fin', default=0.0)
    hours = fields.Float('Diferencia')
    extra_hours = fields.Float('Dietas')
    type = fields.Selection([('I', 'Instalación'), ('O', 'Obras')], string='Tipo')
