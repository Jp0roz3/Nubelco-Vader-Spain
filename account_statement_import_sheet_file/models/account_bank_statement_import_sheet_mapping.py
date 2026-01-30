
from odoo import api, fields, models


class AccountBankStatementImportSheetMapping(models.Model):
    _name = "account.bank.statement.import.sheet.mapping"
    _description = "Account Bank Statement Import Sheet Mapping"

    name = fields.Char(required=True)

    float_thousands_sep = fields.Selection(
        string="Thousands Separator",
        selection=[("dot", "dot (.)"), ("comma", "comma (,)"), ("none", "none")],
        default="comma",
    )
    float_decimal_sep = fields.Selection(
        string="Decimals Separator",
        selection=[("dot", "dot (.)"), ("comma", "comma (,)"), ("none", "none")],
        default="dot",
    )

    file_encoding = fields.Selection(
        string="Encoding",
        selection=[
            ("utf-8", "UTF-8"),
            ("utf-8-sig", "UTF-8 (with BOM)"),
            ("utf-16", "UTF-16"),
            ("utf-16-sig", "UTF-16 (with BOM)"),
            ("windows-1252", "Western (Windows-1252)"),
            ("iso-8859-1", "Western (Latin-1 / ISO 8859-1)"),
            ("iso-8859-2", "Central European (Latin-2 / ISO 8859-2)"),
            ("iso-8859-4", "Baltic (Latin-4 / ISO 8859-4)"),
            ("big5", "Traditional Chinese (big5)"),
            ("gb18030", "Unified Chinese (gb18030)"),
            ("shift_jis", "Japanese (Shift JIS)"),
            ("windows-1251", "Cyrillic (Windows-1251)"),
            ("koi8_r", "Cyrillic (KOI8-R)"),
            ("koi8_u", "Cyrillic (KOI8-U)"),
        ],
        default="utf-8",
    )

    delimiter = fields.Selection(
        string="Delimiter",
        selection=[
            ("dot", "dot (.)"),
            ("comma", "comma (,)"),
            ("semicolon", "semicolon (;)"),
            ("tab", "tab"),
            ("space", "space"),
            ("n/a", "N/A"),
        ],
        default="comma",
    )

    quotechar = fields.Char(string="Text qualifier", size=1, default='"')

    timestamp_format = fields.Char(string="Timestamp Format", required=True)
    timestamp_column = fields.Char(string="Timestamp column", required=True)
    currency_column = fields.Char(string="Currency column")
    amount_column = fields.Char(string="Amount column", required=True)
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

    @api.onchange("float_thousands_sep")
    def onchange_thousands_separator(self):
        if "dot" == self.float_thousands_sep == self.float_decimal_sep:
            self.float_decimal_sep = "comma"
        elif "comma" == self.float_thousands_sep == self.float_decimal_sep:
            self.float_decimal_sep = "dot"

    @api.onchange("float_decimal_sep")
    def onchange_decimal_separator(self):
        if "dot" == self.float_thousands_sep == self.float_decimal_sep:
            self.float_thousands_sep = "comma"
        elif "comma" == self.float_thousands_sep == self.float_decimal_sep:
            self.float_thousands_sep = "dot"

    def _get_float_separators(self):
        self.ensure_one()
        separators = {"dot": ".", "comma": ",", "none": ""}
        return separators[self.float_thousands_sep], separators[self.float_decimal_sep]

    @api.model
    def _decode_column_delimiter_character(self, delimiter):
        return {"dot": ".", "comma": ",", "semicolon": ";", "tab": "	", "space": " "}.get(delimiter)

    def _get_column_delimiter_character(self):
        return self._decode_column_delimiter_character(self.delimiter)
