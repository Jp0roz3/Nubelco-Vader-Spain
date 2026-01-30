
import json
from base64 import b64decode
from os import path

from odoo import _, api, fields, models


class AccountBankStatementImportSheetMappingWizard(models.TransientModel):
    _name = "account.bank.statement.import.sheet.mapping.wizard"
    _description = "Account Bank Statement Import Sheet Mapping Wizard"
    _inherit = ["multi.step.wizard.mixin"]

    attachment_ids = fields.Many2many(
        comodel_name="ir.attachment",
        string="Files",
        required=True,
        relation="account_bank_statement_import_sheet_mapping_wiz_attachment_rel",
    )
    header = fields.Char()

    file_encoding = fields.Selection(string="Encoding", selection=lambda self: self._selection_file_encoding())
    delimiter = fields.Selection(string="Delimiter", selection=lambda self: self._selection_delimiter())
    quotechar = fields.Char(string="Text qualifier", size=1)

    timestamp_column = fields.Char(string="Timestamp column")
    currency_column = fields.Char(string="Currency column")
    amount_column = fields.Char(string="Amount column")
    balance_column = fields.Char(string="Balance column")
    original_currency_column = fields.Char(string="Original currency column")
    original_amount_column = fields.Char(string="Original amount column")
    debit_credit_column = fields.Char(string="Debit/credit column")
    debit_value = fields.Char(string="Debit value", default="D")
    credit_value = fields.Char(string="Credit value", default="C")
    transaction_id_column = fields.Char(string="Unique transaction ID column")
    description_column = fields.Char(string="Description column")
    notes_column = fields.Char(string="Notes column")
    reference_column = fields.Char(string="Reference column")
    partner_name_column = fields.Char(string="Partner Name column")
    bank_name_column = fields.Char(string="Bank Name column")
    bank_account_column = fields.Char(string="Bank Account column")

    @api.model
    def _selection_file_encoding(self):
        return self.env["account.bank.statement.import.sheet.mapping"]._fields["file_encoding"].selection

    @api.model
    def _selection_delimiter(self):
        return self.env["account.bank.statement.import.sheet.mapping"]._fields["delimiter"].selection

    @api.onchange("attachment_ids")
    def _onchange_attachment_ids(self):
        Parser = self.env["account.bank.statement.import.sheet.parser"]
        Mapping = self.env["account.bank.statement.import.sheet.mapping"]
        if not self.attachment_ids:
            return
        csv_options = {}
        if self.delimiter:
            csv_options["delimiter"] = Mapping._decode_column_delimiter_character(self.delimiter)
        if self.quotechar:
            csv_options["quotechar"] = self.quotechar
        header = []
        for data_file in self.attachment_ids:
            header += Parser.parse_header(b64decode(data_file.datas), self.file_encoding, csv_options)
        self.header = json.dumps(list(set(header)))

    @api.model
    def statement_columns(self):
        header = self.env.context.get("header")
        if not header:
            return []
        return [(x, x) for x in json.loads(header)]

    def _get_mapping_values(self):
        self.ensure_one()
        filename = " & ".join(self.attachment_ids.mapped("name"))
        return {
            "name": _("Mapping from %s") % path.basename(filename),
            "float_thousands_sep": "comma",
            "float_decimal_sep": "dot",
            "file_encoding": self.file_encoding,
            "delimiter": self.delimiter,
            "quotechar": self.quotechar,
            "timestamp_format": "%m/%d/%Y",
            "timestamp_column": self.timestamp_column,
            "currency_column": self.currency_column,
            "amount_column": self.amount_column,
            "balance_column": self.balance_column,
            "original_currency_column": self.original_currency_column,
            "original_amount_column": self.original_amount_column,
            "debit_credit_column": self.debit_credit_column,
            "debit_value": self.debit_value,
            "credit_value": self.credit_value,
            "transaction_id_column": self.transaction_id_column,
            "description_column": self.description_column,
            "notes_column": self.notes_column,
            "reference_column": self.reference_column,
            "partner_name_column": self.partner_name_column,
            "bank_name_column": self.bank_name_column,
            "bank_account_column": self.bank_account_column,
        }

    def import_mapping(self):
        self.ensure_one()
        mapping = self.env["account.bank.statement.import.sheet.mapping"].create(self._get_mapping_values())
        return {
            "type": "ir.actions.act_window",
            "name": _("Imported Mapping"),
            "res_model": "account.bank.statement.import.sheet.mapping",
            "res_id": mapping.id,
            "view_mode": "form",
            "target": "current",
        }
