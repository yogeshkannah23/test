# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
import re
from frappe import _

from frappe.model.document import Document
from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.constant_var import SENDER_MAIL_ID


GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

def get_permission_query_conditions(user):
    if user == 'Administrator':
        return ""
    else:
        return f"""(`tabEnterprise`.cadastral_parent IN (SELECT DISTINCT parent FROM `tabCadastral Emails`  as ts
        WHERE parentfield in ('said_chiefs', 'plate_investigators', 'supervisors', 'investigators') AND ts.email = '{user}')
        )"""

class Enterprise(Document):
    def validate(self):
        self.workflow_state = self.status
        self.validate_ncc_tan()
        self.sanitize_fields(['ncc_tan', 'acronym', 'rccm_trade_and_personal_property_credit_register',
                            'unique_land_identifier_of_ivory_coast'])
        self.validate_unique_land_identifier()

    def on_update(self):
        self.mail_notification()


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

    def get_emails(self, status):
        query = f"""SELECT DISTINCT email FROM `tabCadastral Emails` AS ts
            WHERE parentfield IN ({status}) AND ts.parent = '{self.cadastral_parent}'"""
        
        email_dict = frappe.db.sql(query, as_dict=True)
        return [e.get('email') for e in email_dict]

    def mail_notification(self):
        status = None
        subject = ""
        mail_template = 'templates/mail/enterprise_approval.html'
        if self.status == 'Pending Verification':
            status = "'plate_investigators'"
            subject = frappe.render_template('{{ __("Request for approval")}}', {"__": _})
        elif self.status == 'Pending Supervisor Validation':
            status = "'supervisors'"
            subject = frappe.render_template('{{ __("Request for approval")}}', {"__": _})
        elif self.status == 'Pending SAID Chief Approval':
            status = "'said_chiefs'"
            subject = frappe.render_template('{{ __("Request for approval")}}', {"__": _})
        elif self.status == 'Rejected' and self._doc_before_save.status == 'Pending Supervisor Validation':
            status = "'plate_investigators', 'investigators'"
            mail_template = 'templates/mail/enterprise_reject.html'
            subject = frappe.render_template('{{ __("Rejected")}}', {"__": _})
        elif self.status == 'Rejected' and self._doc_before_save.status == 'Pending SAID Chief Approval':
            status = "'plate_investigators', 'investigators', 'supervisors'"
            mail_template = 'templates/mail/enterprise_reject.html'
            subject = frappe.render_template('{{ __("Rejected")}}', {"__": _})
        elif self.status == 'Completed':
            status = "'plate_investigators', 'investigators', 'supervisors'"
            mail_template = 'templates/mail/enterprise_completion.html'
            subject = frappe.render_template('{{ __("Survey Validated")}}', {"__": _})

        if status:
            emails = self.get_emails(status)
            if emails:
                context = {"__": _, "url": self.get_url()}
                message = frappe.render_template(mail_template, context)
                self.send_mail(emails, subject, message)

    def send_mail(self, emails, subject, content):
        frappe.sendmail(
            recipients=emails,
            sender=SENDER_MAIL_ID,
            subject=subject,
            message=content,
        )