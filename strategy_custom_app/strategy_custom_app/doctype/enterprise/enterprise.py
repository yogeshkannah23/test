# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
import re
import pandas as pd
from frappe import _
import json

from frappe.model.document import Document
from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.constant_var import SENDER_MAIL_ID
from strategy_custom_app.strategy_custom_app.db.sigici_data import get_sigic_data_based_sigic
from strategy_custom_app.strategy_custom_app.api.utilities_property_update import update_cadastral_status

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")



def get_permission_query_conditions(user):
    if user == 'Administrator' or ("Observer" in frappe.get_roles(frappe.session.user)) or ("Survey Admin" in frappe.get_roles(frappe.session.user)):
        return ""
    else:
        return f"""(`tabEnterprise`.cadastral_parent IN (SELECT DISTINCT parent FROM `tabCadastral Emails`  as ts
        WHERE parentfield in ('said_chiefs', 'plate_investigators', 'supervisors', 'investigators') AND ts.email = '{user}')
        )"""

class Enterprise(Document):
    def validate(self):
        self.validate_duplicate_entry()
        self.workflow_state = self.status
        self.validate_ncc_tan()
        self.validate_alphanumeric_field_format(['ncc_tan', 
                            'unique_land_identifier_of_ivory_coast'])
        self.validate_hyphenated_alphanumeric_format(['rccm_trade_and_personal_property_credit_register'])
        self.validate_custom_alphanumeric_format(['acronym', 'pada'])
        self.validate_currency_format(['annual_rental_value', 'share_capital'])
        self.validate_unique_land_identifier()
        # self.validate_phone_number_fields()
        self.update_workflow_details()

    def validate_duplicate_entry(self):
        if not self._doc_before_save:
            enterprises = frappe.db.sql(f""" SELECT name_or_business_name
                                            from tabEnterprise te 
                                            where te.cadastral_parent = '{self.cadastral_parent }' and te.name_or_business_name = '{self.name_or_business_name}' """)
            if enterprises:
                frappe.throw(_("The 'Name or Business Name' already exists for this enterprise under the cadastral parcel {0}").format(self.cadastral_parent))

    def on_update(self):
        self.mail_notification()
        self.popup_on_reject()

    def after_insert(self):
        if self.cadastral_parent:
            frappe.enqueue(
                update_cadastral_status,
                queue='long',  
                timeout=600,   
                cadastral_parent=self.cadastral_parent,
                doc = self.name
            )

    def popup_on_reject(self):
        if self._doc_before_save:
            if 'Rejected' not in self._doc_before_save.status and 'Rejected' in self.status:
                frappe.msgprint(_("Please add the Rejection reason in the below comment section"))

        
    def validate_phone_number_fields(self):
        if self.status == 'Submitted':
            frappe.utils.validate_phone_number_with_country_code(phone_number=self.telephone_sigici, fieldname='telephone_sigici')

        # if self.main_activity_sigici:
        #     if not frappe.db.exists("Enterprise Main Activity", self.main_activity_sigici):
        #         frappe.throw(_("Invalid Main Activity: {0}").format(self.main_activity_sigici))

    def validate_ncc_tan(self):
        if self.ncc_taxpayer_account_number == 'NCC existant' and self.ncc_tan:
            ncc_tan_value = self.ncc_tan
            ncc_pattern = r'^(?=.*[A-Z])(?=(.*\d){7})[A-Z0-9]{8}$'

            if not re.match(ncc_pattern, ncc_tan_value):
                frappe.throw(_("Invalid NCC TAN format. It should contain 7 digits and 1 Capital."))


    def validate_currency_format(self, fields):
        for field in fields:
            if hasattr(self, field):
                field_value = getattr(self, field)

                if field_value and field_value > 999999999999:
                    field_label = frappe.get_meta('Enterprise').get_field(field).label
                    frappe.throw(_(f"Invalid value for {field_label}. Please enter a value below 1,00,00,00,00,000.00."))

        
    def validate_hyphenated_alphanumeric_format(self, fields):
        for field in fields:
            if hasattr(self, field):
                field_value = getattr(self, field)

                if field_value and not re.match(r'^[a-zA-Z0-9]+(-[a-zA-Z0-9]+)*$', field_value):
                    field_label = frappe.get_meta('Enterprise').get_field(field).label
                    frappe.throw(_(f"Invalid value for {field_label}. Only hyphenated alphanumeric characters are allowed."))


    def validate_custom_alphanumeric_format(self, fields):
        """
            Validates the format of fields to ensure they only contain alphanumeric characters, 
            spaces, hyphens, and underscores. The field value must:
            - Start and end with an alphanumeric character.
            - Contain only letters, numbers, spaces, hyphens, or underscores in between.
        """

        for field in fields:
            if hasattr(self, field):
                field_value = getattr(self, field)

                if field_value and not re.match(r'^[a-zA-Z0-9][a-zA-Z0-9 _-]*[a-zA-Z0-9]$', field_value):
                    field_label = frappe.get_meta('Enterprise').get_field(field).label
                    frappe.throw(_(f"Invalid value for {field_label}. Only alphanumeric characters, spaces, hyphens, and underscores are allowed."))


    def validate_alphanumeric_field_format(self, fields):
        for field in fields:
            if hasattr(self, field):
                field_value = getattr(self, field)

                if field_value and not re.match(r'^[a-zA-Z0-9]*$', field_value):
                    field_label = frappe.get_meta('Enterprise').get_field(field).label
                    frappe.throw(_(f"Invalid value for {field_label}. Only alphanumeric characters are allowed."))


    def validate_unique_land_identifier(doc):
        if doc.unique_land_identifier_of_ivory_coast:
            value = doc.unique_land_identifier_of_ivory_coast
            
            if len(value) > 20:
                truncated_value = value[:20]
                doc.unique_land_identifier_of_ivory_coast = truncated_value 
                frappe.throw(_("Only 20 characters are allowed. The value has been truncated."))


    def get_emails(self, status):
        query = f"""SELECT DISTINCT email FROM `tabCadastral Emails` AS ts
            WHERE parentfield IN ({status}) AND ts.parent = '{self.cadastral_parent}'"""
        
        email_dict = frappe.db.sql(query, as_dict=True)
        return [e.get('email') for e in email_dict]

    def mail_notification(self):
        status = None
        subject = ""
        mail_template = 'templates/mail/enterprise_approval.html'
        if self._doc_before_save and self._doc_before_save.status != self.status:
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
            elif self.status == 'Submitted':
                status = "'plate_investigators', 'investigators', 'supervisors'"
                mail_template = 'templates/mail/enterprise_completion.html'
                subject = frappe.render_template('{{ __("Survey Validated")}}', {"__": _})

            if status:
                emails = self.get_emails(status)
                if emails:
                    context = {"__": frappe._, "url": self.get_url()}
                    message = frappe.render_template(mail_template, context)
                    self.send_mail(emails, subject, message)

    def send_mail(self, emails, subject, content):
        frappe.sendmail(
            recipients=emails,
            sender=SENDER_MAIL_ID,
            subject=subject,
            message=content,
        )

    def update_workflow_details(self):
        user = frappe.get_user()
        full_name = user.doc.full_name
        email = user.name
        cur_date_time = frappe.utils.get_datetime()
        
        if self.status == 'Pending Verification':
            self.investigation_time = cur_date_time
            self.investigation_completion_time = cur_date_time
            self.investigator_agent_check_carried_out_time = cur_date_time
            self.investigator_name = full_name
            self.investigator_email = email

        elif self.status == 'Pending Supervisor Validation':
            self.supervisor_check_carried_out_time = cur_date_time
            self.investigator_agent_check_completed_time = cur_date_time
            self.investigator_agent_email = email
            self.investigator_agent_name = full_name
            # Update the fields from SIGIC database
            if self.ncc_taxpayer_account_number == 'NCC existant':
                self.get_sigic_data()

        elif self.status in ('Pending SAID Chief Approval', 'Supervisor Rejected'):
            self.supervisor_check_completed_time = cur_date_time
            self.said_cheif_check_carried_out_time = cur_date_time
            self.supervisor_email = email
            self.supervisor_name = full_name

        elif self.status in ('Submitted', 'SAID Cheif Rejected'):
            self.said_cheif_check_completed_time = cur_date_time
            self.said_cheif_email = email
            self.said_cheif_name = full_name


    def get_sigic_data(self):
        sigici_data = get_sigic_data_based_sigic(self.ncc_tan)

        self.email_sigici = sigici_data.get('email_sigici')
        self.name_sigici = sigici_data.get('name_sigici')
        self.first_name_sigici = sigici_data.get('first_name_sigici')
        self.main_activity_sigici = sigici_data.get('main_activity_sigici')
        self.tax_regime_sigici = sigici_data.get('tax_regime_sigici')
        self.telephone_sigici = sigici_data.get('telephone_sigici')
        self.rccm_sigici = sigici_data.get('rccm_sigici')
        self.share_capital_sigici = sigici_data.get('share_capital_sigici')
        self.start_of_activity_sigici = sigici_data.get('start_of_activity_sigici')
        self.postal_address_sigici = sigici_data.get('postal_address_sigici')
        
    def get_contribuable_data(self):
        try:
            file_url = "/files/t_contribuable.json"
            file_doc = frappe.get_doc("File", {"file_url": file_url})

            if file_doc or hasattr(file_doc, 'file_name'):
                file_path = frappe.get_site_path("public", "files", file_doc.file_name)
            if not os.path.exists(file_path):
                return None
            t_contribuable_df = pd.read_json(file_path)
            if ['items' in t_contribuable_df.columns]:
                t_contribuable = pd.json_normalize(t_contribuable_df['items'])

                contribuable_data = t_contribuable[t_contribuable['ncc'] == self.ncc_tan]
                contribuable_data = contribuable_data.fillna(0)
                if not contribuable_data.empty:
                    self.email_sigici = contribuable_data.email.values[0] if contribuable_data.email.values else ""
                    self.name_sigici = contribuable_data.nom.values[0] if contribuable_data.nom.values else ""
                    self.first_name_sigici = contribuable_data.prenom.values[0] if  contribuable_data.prenom.values else ""
                    self.main_activity_sigici = sigici_link_data(contribuable_data, 'main_activity_sigici', ['libel'])
                    self.tax_regime_sigici = sigici_link_data(contribuable_data, 'tax_regime_sigici', ['libelle_regime'])
                    self.telephone_sigici = '+225-'+contribuable_data.telephone.values[0] if contribuable_data.telephone.values else ""
        except Exception as e:
            pass

@frappe.whitelist()
def sigici_link_data(file_obj, obj, fields):
    if obj == 'main_activity_sigici':
        data = file_obj.activite_id.values[0] if file_obj.activite_id.values else ""
        doc_name = "Enterprise Main Activity"
    else:
        data = file_obj.contribuable_regime_id.iloc[0].item() if file_obj.contribuable_regime_id.values else ""
        doc_name = "Enterprise Tax Regime"


    if not frappe.db.exists(doc_name, data):
        return ''
    else:
        return data

    
@frappe.whitelist()
def get_fields_to_make_read_only(doc):
    # enterprise_file_path = 'apps/strategy_custom_app/strategy_custom_app/strategy_custom_app/doctype/enterprise/enterprise.json'
    enterprise_file_path = os.path.join(
        frappe.get_app_path('strategy_custom_app'),
        'strategy_custom_app', 'doctype', 'enterprise', 'enterprise.json'
    )
    detail = json.loads(doc)

    with open(enterprise_file_path, 'r', encoding='ISO-8859-1') as file:
        data = json.loads(file.read())
        fields = data.get('fields')
        if fields:
            
            find_readonly_fields = [ f for f in fields if f.get('fieldtype') not in ['Column Break', 'Section Break', 'Tab Break'] and not f.get('reqd') and not f.get('hidden')  ]
            result_fields = [field for field in find_readonly_fields if not detail.get(field.get('fieldname'))]
            user = frappe.session.user
            language = frappe.db.get_value('User', user, 'language')
            if language == 'fr':
                output_fields = get_translated_text(result_fields)
                return output_fields
            return result_fields

def get_translated_text(fields):
    field_labels = [f.get('label') for f in fields]
    translated_text = frappe.get_all('Translation', fields=['source_text', 'translated_text'], 
                   filters=[['source_text', 'in', field_labels]])
    translated_label_dict = {t.get('source_text'): t.get('translated_text') for t in translated_text}
    [f.update({'translate': translated_label_dict.get(f.get('label'))}) for f in fields]
    
    return fields


@frappe.whitelist()
def export_enterprise_geojson(filters=None):
    if filters:
        filters = json.loads(filters) if isinstance(filters, str) else filters
    else:
        filters = []

    enterprises = frappe.get_all("Enterprise", fields=["*"], filters=filters)

    if not enterprises:
        return None

    features = []
    for e in enterprises:
        try:
            geom = json.loads(e.geometry) if e.get("geometry") else None
        except Exception:
            geom = None

        if not geom and e.get("longitude") and e.get("latitude"):
            geom = {
                "type": "Point",
                "coordinates": [e.longitude, e.latitude]
            }
            
        features.append({
            "type": "Feature",
            "properties": {k: v for k, v in e.items() if k != "geometry"},
            "geometry": geom
        })

    geojson = {
        "type": "FeatureCollection",
        "name": "Enterprise Data",
        "crs": {
            "type": "name",
            "properties": {
                "name": "urn:ogc:def:crs:OGC:1.3:CRS84"  # WGS 84
            }
        },
        "features": features
    }

    return geojson


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def search_cadastral_parcel(doctype, txt, searchfield, start, page_len, filters):
    return frappe.db.sql("""
        SELECT name, cadastral_parcel
        FROM `tabCadastral Parcel`
        WHERE name LIKE %s
        ORDER BY creation DESC
        LIMIT %s OFFSET %s
    """, ("%" + txt + "%", page_len, start))


@frappe.whitelist()
def search_enterprises_by_parcel(txt="", limit=10, cadastral_parcel=None):
    return frappe.get_all(
        "Enterprise",
        fields=["name"],
        limit=limit,
        or_filters={"name": ["like", f"%{txt}%"]}
    )

@frappe.whitelist()
def process_enterprise_attachment(enterprise_names, action, cadastral_parcel=None):
    if isinstance(enterprise_names, str):
        try:
            enterprise_names = json.loads(enterprise_names)
        except Exception:
            enterprise_names = enterprise_names.split(",")

    if not enterprise_names:
        frappe.throw(_("No enterprises selected."))

    if action == "Detach":
        for ent in enterprise_names:
            ent = ent.strip()
            if not ent:
                continue
            if frappe.db.exists("Enterprise", ent):
                frappe.db.set_value("Enterprise",ent,
                    {
                    "cadastral_parent": None,
                    "modified_by": frappe.session.user,
                    "modified": frappe.utils.now()
                    },
                    update_modified=False
                )
    elif action == "Attach":
        if not cadastral_parcel:
            frappe.throw(_("Cadastral Parcel is required when attaching with enterprise."))
        if not frappe.db.exists("Cadastral Parcel", cadastral_parcel):
            frappe.throw(_("Cadastral Parcel '{0}' not found.").format(cadastral_parcel))
        for ent in enterprise_names:
            ent = ent.strip()
            if not ent:
                continue
            if frappe.db.exists("Enterprise", ent):
                frappe.db.set_value("Enterprise",ent,
                    {
                    "cadastral_parent": cadastral_parcel,
                    "modified_by": frappe.session.user,
                    "modified": frappe.utils.now()
                    },
                    update_modified=False
                )
    else:
        frappe.throw(_("Invalid action: {0}. Allowed values are 'Attach' or 'Detach'.").format(action))
    return {"status": "success", "action": action, "enterprises": enterprise_names}
    