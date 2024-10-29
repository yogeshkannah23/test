# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
from frappe.model.document import Document
from requests.auth import HTTPBasicAuth
import re

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

class Enterprise(Document):
    def validate(self):
        self.validate_ncc_tan()
        self.sanitize_fields(['ncc_tan', 'acronym', 'rccm_trade_and_personal_property_credit_register',
                              'unique_land_identifier_of_ivory_coast'])
        self.validate_unique_land_identifier()


    def validate_ncc_tan(self):
        if self.ncc_taxpayer_account_number == 'NCC existant' and self.ncc_tan:
            ncc_tan_value = self.ncc_tan
            ncc_pattern = r"^[A-Z][0-9]{7}$"

            if not re.match(ncc_pattern, ncc_tan_value):
                frappe.throw("Invalid NCC TAN format. It should start with a letter followed by 7 digits.")


    def sanitize_fields(self, fields):
        for field in fields:
            if hasattr(self, field):
                field_value = getattr(self, field)

                if field_value and not re.match(r'^[a-zA-Z0-9]*$', field_value):
                    frappe.throw(f"Invalid value for {field}. Only alphanumeric characters are allowed.")


    def validate_unique_land_identifier(doc):
        if doc.unique_land_identifier_of_ivory_coast:
            value = doc.unique_land_identifier_of_ivory_coast
            
            if len(value) > 20:
                truncated_value = value[:20]
                doc.unique_land_identifier_of_ivory_coast = truncated_value 
                frappe.throw("Only 20 characters are allowed. The value has been truncated.")
