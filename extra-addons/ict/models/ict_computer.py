# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

class ICTComputer(models.Model):
    _name = 'ict.computer'
    _description = 'ICT Computer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _inherits = {'maintenance.equipment': 'equipment_id'}

    equipment_id = fields.Many2one('maintenance.equipment', string='Related Equipment', required=True,
        ondelete='restrict', auto_join=True, index=True, help='Equipment-related data of the computer')

    # Inherited Equipment Fields
    # # name = fields.Char('Equipment Name', required=True, translate=True)
    # # active = fields.Boolean(default=True)
    # # owner_user_id = fields.Many2one('res.users', string='Owner', tracking=True)
    # # category_id = fields.Many2one('maintenance.equipment.category', string='Equipment Category',
    # #                               tracking=True, group_expand='_read_group_category_ids')
    # # partner_id = fields.Many2one('res.partner', string='Vendor', check_company=True)
    # # partner_ref = fields.Char('Vendor Reference')
    # # location = fields.Char('Location')
    # # model = fields.Char('Model')
    # # serial_no = fields.Char('Serial Number', copy=False)
    # # assign_date = fields.Date('Assigned Date', tracking=True)
    # # cost = fields.Float('Cost')
    # # note = fields.Html('Note')
    # # warranty_date = fields.Date('Warranty Expiration Date')
    # # color = fields.Integer('Color Index')
    # # scrap_date = fields.Date('Scrap Date')
    # # maintenance_ids = fields.One2many('maintenance.request', 'equipment_id')
    # # equipment_properties = fields.Properties('Properties', definition='category_id.equipment_properties_definition', copy=True)
    # # match_serial = fields.Boolean(compute='_compute_match_serial')

    # Hardware
    pc_type = fields.Selection([
        ('desktop', 'Desktop'),
        ('laptop', 'Laptop'),
        ('server', 'Server'),
    ], string='Type *', required=True, default='desktop')

    brand = fields.Char(string='Brand *', required=True)
    processor_model = fields.Char(string='Processor', compute='_compute_component', store=True)
    total_memory_gb = fields.Integer(string='Total Memory (GB)', compute='_compute_component', store=True)
    total_storage_gb = fields.Integer(string='Total Storage (GB)', compute='_compute_component', store=True)

    component_ids  = fields.One2many('ict.computer.component', 'computer_id', 'Components', domain=[('is_active', '=', True)])

    # Software
    operating_system = fields.Selection([
        ('linux', 'Linux'),
        ('macos', 'MacOS'),
        ('windows_10', 'Windows 10'),
        ('windows_11', 'Windows 11'),
        ('windows_server', 'Windows Server'),
    ], string='Operating System', default='windows_10')

    os_version = fields.Char(string='OS Version')
    ip_address = fields.Char(string='IP Address')
    mac_address = fields.Char(string='MAC Address')
    uuid = fields.Char()
    architecture = fields.Char()
    domain_id = fields.Many2one(string='Domain', comodel_name='mail.alias.domain', default=lambda self: self.env.company.alias_domain_id.id)

    application_ids = fields.Many2many('ict.computer.application', 'ict_computer_application_rel', 'computer_id', 'application_id', 'Applications')

    # Assignment & Location
    employee_ids = fields.Many2many('ict.employee', 'ict_computer_employee_rel', 'computer_id', 'employee_id', 'Assigned Employees')
    responsible_name = fields.Char(string='Responsible', compute='_compute_responsible', store=True,
                                    help="The first employee selected will be considered the team's top manager.")
    # local_name = fields.Char(related='employee_ids.department_id.name', string='Dpt. Location', readonly=True)
    
    # General Information
    state = fields.Selection([
        ('available', 'Available'),
        ('assigned', 'Assigned'),
        ('repair', 'Under Repair'),
        ('retired', 'Retired'),
    ], string='Status', default='available', tracking=True)
    physical_condition = fields.Selection([
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
    ], string='Physical Condition', default='good')

    purchase_date = fields.Date(string='Purchase Date', default=fields.Date.today())
    inventory_number = fields.Char('Inventory Number')
    seal = fields.Char()
    ocs_external_id = fields.Integer(index=True)
    
    # qrcode_image = fields.Binary("QRCode", compute='get_qrimage')

    # To know the state in the importation...
    # 1 -> Imported.
    # 2 -> Updated first time.
    # 3 -> Updated more than once time.
    # importation_state = fields.Selection([('1', '1'), ('2', '2'), ('3', '3')], default='1')
    # information_updated_date = fields.Datetime()

    # ============================================================
    # CONSTRAINTS
    # ============================================================
    _unique_equipment = models.Constraint(
        'UNIQUE(equipment_id)',
        'This Maintenance Equipment is already associated with another asset!'
    )

    _unique_seal = models.Constraint(
        'UNIQUE(seal)',
        'This Seal is already associated with another asset!'
    )

    _unique_ip = models.Constraint(
        'UNIQUE(ip_address)',
        'This IP address is already associated with another asset!'
    )

    _unique_mac = models.Constraint(
        'UNIQUE(mac_address)',
        'This MAC address is already associated with another asset!'
    )

    _unique_inventory = models.Constraint(
        'UNIQUE(inventory_number)',
        'This Inventory Number is already associated with another asset!'
    )

    # ============================================================
    # COMPUTE METHODS
    # ============================================================
    @api.depends('employee_ids')
    def _compute_responsible(self):
        for pc in self:
            if pc.employee_ids:
                responsible = pc.employee_ids[0].employee_id
                pc.equipment_id.employee_id = responsible
                if responsible.name != pc.responsible_name:
                    pc.responsible_name = responsible.name
            else:
                pc.responsible_name = False
                pc.equipment_id.employee_id = False

    @api.depends('component_ids')
    def _compute_component(self):
        for pc in self:
            total_memory  = 0
            total_storage = 0
            micro = self.env['ict.computer.component']

            for component in pc.component_ids:
                type_ = component.component_type
                if type_ == 'processor':
                    micro |= component
                elif type_ == 'memory':
                    total_memory += component.capacity
                elif type_ == 'storage':
                    total_storage += component.disk_size
            
            pc.processor_model  = micro[0].model_custom if micro else False
            pc.total_memory_gb  = total_memory
            pc.total_storage_gb = total_storage

    # ============================================================
    # ONCHANGE METHODS
    # ============================================================
    @api.onchange('component_ids')
    def _onchange_model(self):
        for component in self.component_ids:
            type_ = component.component_type
            if type_ == 'board':
                self.equipment_id.model = component.model_custom
                break

    @api.onchange('employee_ids')
    def _onchange_employee_ids(self):
        if self.employee_ids:
            self.state = 'assigned'
            self.assign_date = fields.Date.today()
        else:
            self.state = 'available'
            self.assign_date = False

    # ============================================================
    # OVERRIDE METHODS
    # ============================================================
    @api.model_create_multi
    def create(self, vals_list):
        computers = super().create(vals_list)
        for computer in computers:
            # subscribe employees when equipment assign to him.
            partner_ids = []
            for employee in computer.employee_ids:
                if employee.user_id:
                    partner_ids.append(employee.user_id.partner_id.id)
            if partner_ids:
                computer.message_subscribe(partner_ids=partner_ids)
        return computers

    def write(self, vals):
        partner_ids = []
        # subscribe employees when equipment assign to him.
        if vals.get('employee_ids'):
            employees = self.env['ict.employee'].browse([t[1] for t in vals['employee_ids']])
            for employee in employees:
                if employee.user_id:
                    partner_ids.append(employee.user_id.partner_id.id)
        if partner_ids:
            self.message_subscribe(partner_ids=partner_ids)
        return super(ICTComputer, self).write(vals)

    def unlink(self):
        """ Clear equipment models records """
        equipment_ids = self.mapped('equipment_id')
        result = super(ICTComputer, self).unlink()
        if equipment_ids:
            try:
                equipment_ids.unlink()
            except UserError as e:
                _logger.error(e)
                raise UserError(_('Cannot delete the associated equipment because it has other dependencies. Please remove those dependencies first.'))
        return result

    # ============================================================
    # GENERAL METHODS
    # ============================================================
    @api.model
    def get_kanban_stats(self, options=None):
        """ Get statistics for kanban view """
        # Si se pasa last_month como opción, calcular estadísticas del mes anterior
        if options and options.get('last_month'):
            from datetime import datetime, timedelta
            today = datetime.now()
            first_day_current = today.replace(day=1)
            last_month = first_day_current - timedelta(days=1)
            first_day_last = last_month.replace(day=1)
            
            domain = [
                ('create_date', '>=', first_day_last.strftime('%Y-%m-%d')),
                ('create_date', '<=', last_month.strftime('%Y-%m-%d')),
                ('active', '=', True)
            ]
        else:
            domain = [('active', '=', True)]
        
        total = self.search_count(domain)
        
        # Get counts by state
        states = ['available', 'assigned', 'repair', 'retired']
        by_status = {}
        
        for state in states:
            state_domain = domain + [('state', '=', state)]
            count = self.search_count(state_domain)
            if count > 0 or options:  # Incluir cero si hay opciones para mantener estructura
                by_status[state] = count
        
        return {
            'total': total,
            'by_status': by_status
        }

    # Get Components
    def get_component(self, component_type):
        return self.component_ids.filtered_domain([('component_type', '=', component_type)])
    def ups(self):
        return self.get_component('ups')
    def board(self):
        return self.get_component('board')
    def memory(self):
        return self.get_component('memory')
    def scanner(self):
        return self.get_component('scanner')
    def speaker(self):
        return self.get_component('speaker')
    def storage(self):
        return self.get_component('storage')
    def monitor(self):
        return self.get_component('monitor')
    def printer(self):
        return self.get_component('printer')
    def processor(self):
        return self.get_component('processor')
    def video_card(self):
        return self.get_component('video_card')

    def action_send_repair(self):
        self.state = 'repair'

    def action_retire(self):
        self.state = 'retired'
        self.scrap_date = fields.Date.today()

    # @api.constrains('active')
    # def _check_no_active_computers(self):
    #     """Evita archivar un equipo si aún tiene computadoras activas que lo referencian."""
    #     for record in self:
    #         if not record.active:
    #             # Busca computadoras activas que apunten a este equipo.
    #             active_computers = self.env['computer.computer'].search_count([
    #                 ('equipment_id', '=', record.id),
    #                 ('active', '=', True)
    #             ])
    #             if active_computers:
    #                 raise UserError(_(
    #                     "No se puede archivar el equipo '%s' porque tiene %d computadora(s) activa(s) asociada(s).",
    #                     record.name, active_computers
    #                 ))

    # @api.onchange('equipment_assign_to')
    # def _onchange_equipment_assign_to(self):
    #     if self.equipment_assign_to == 'department':
    #         self.employee_ids = False