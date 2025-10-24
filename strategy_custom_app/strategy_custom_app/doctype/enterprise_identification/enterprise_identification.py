# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
from frappe import _
from strategy_custom_app.strategy_custom_app.api.utilities_property_update import update_cadastral_status


def get_permission_query_conditions(user):
    if user == 'Administrator' or ("Observer" in frappe.get_roles(frappe.session.user)) or ("Survey Admin" in frappe.get_roles(frappe.session.user)):
        return ""
    else:
        return f"""(`tabEnterprise Identification`.cadastral_parent IN (SELECT DISTINCT parent FROM `tabCadastral Emails`  as ts
        WHERE parentfield in ('said_chiefs', 'plate_investigators', 'supervisors', 'investigators') AND ts.email = '{user}')
        )"""
	

class EnterpriseIdentification(Document):

    def validate(self):
        self.update_workflow_details()
        self.validate_dublicate_entry()
    
    def update_workflow_details(self):
        user = frappe.get_user()
        
        full_name = user.doc.full_name
        email = user.name
        cur_date_time = frappe.utils.get_datetime()
        
        if "Survey Admin" in user.get_roles():
            self.survey_admin__check_carried_out_time = cur_date_time
            self.survey_admin_check_completed_time = cur_date_time
            self.survey_admin_email = email
            self.survey_admin_name = full_name
                
        elif "Investigator" in user.get_roles():
            self.investigation_time = cur_date_time
            self.investigation_completion_time = cur_date_time
            self.investigator_name = full_name
            self.investigator_email = email

    def validate_dublicate_entry(self):
        if not self._doc_before_save:
            enterprises_identification = frappe.db.sql(f""" 
                SELECT name_or_trade_name 
                FROM `tabEnterprise Identification` tei 
                WHERE tei.cadastral_parent = '{self.cadastral_parent}' 
                  AND tei.name_or_trade_name = '{self.name_or_trade_name}' 
            """)

            if enterprises_identification:
                frappe.throw(_(
                    "The 'Name or Trade Name' already exists for this enterprise identification under the cadastral parcel {0}"
                ).format(self.cadastral_parent))
    
    def after_insert(self):
        if self.cadastral_parent:
            frappe.enqueue(
                update_cadastral_status,
                queue='long',  
                timeout=600,   
                cadastral_parent=self.cadastral_parent,
                doc = self.name
            )




@frappe.whitelist()
def export_enterprise_identification_geojson(filters=None):
    if filters:
        filters = json.loads(filters) if isinstance(filters, str) else filters
    else:
        filters = []

    records = frappe.get_all("Enterprise Identification", fields=["*"], filters=filters)
    if not records:
        return None

    features = []
    for r in records:
        try:
            geom = json.loads(r.geometry) if r.get("geometry") else None
        except Exception:
            geom = None

        if not geom and r.get("longitude") and r.get("latitude"):
            geom = {
                "type": "Point",
                "coordinates": [r.longitude, r.latitude]
            }

        features.append({
            "type": "Feature",
            "properties": {k: v for k, v in r.items() if k != "geometry"},
            "geometry": geom
        })

    geojson = {
        "type": "FeatureCollection",
        "name": "Enterprise Identification Data",
        "crs": {
            "type": "name",
            "properties": {
                "name": "urn:ogc:def:crs:OGC:1.3:CRS84"
            }
        },
        "features": features
    }
    return geojson


@frappe.whitelist()
def get_cadastral_parents(identification_names):
    if isinstance(identification_names, str):
        identification_names = json.loads(identification_names)

    result = []
    for name in identification_names:
        cadastral_parent = frappe.db.get_value(
            "Enterprise Identification", name, "cadastral_parent"
        )
        cadastral_parcel = None
        if cadastral_parent:
            cadastral_parcel = frappe.db.get_value(
                "Cadastral Parcel", cadastral_parent, "cadastral_parcel"
            )
        result.append({
            "name": name,
            "cadastral_parent": cadastral_parent,
            "cadastral_parcel": cadastral_parcel
        })
    return result


@frappe.whitelist()
def process_enterprise_identification_attachment(identification_names, action, cadastral_parcel=None):
    if isinstance(identification_names, str):
        try:
            identification_names = json.loads(identification_names)
        except Exception:
            identification_names = identification_names.split(",")

    if not identification_names:
        frappe.throw(_("No enterprises Identification selected."))

    if action == "Detach":
        for ent in identification_names:
            ent = ent.strip()
            if not ent:
                continue
            if frappe.db.exists("Enterprise Identification", ent):
                frappe.db.set_value("Enterprise Identification",ent,
                    {
                    "cadastral_parent": None,
                    "modified_by": frappe.session.user,
                    "modified": frappe.utils.now()
                    },
                    update_modified=False
                )
    elif action == "Attach":
        if not cadastral_parcel:
            frappe.throw(_("Cadastral Parcel is required when attaching with enterprise identification."))
        if not frappe.db.exists("Cadastral Parcel", cadastral_parcel):
            frappe.throw(_("Cadastral Parcel '{0}' not found.").format(cadastral_parcel))
        for ent in identification_names:
            ent = ent.strip()
            if not ent:
                continue
            if frappe.db.exists("Enterprise Identification", ent):
                frappe.db.set_value("Enterprise Identification",ent,
                    {
                    "cadastral_parent": cadastral_parcel,
                    "modified_by": frappe.session.user,
                    "modified": frappe.utils.now()
                    },
                    update_modified=False
                )
    else:
        frappe.throw(_("Invalid action: {0}. Allowed values are 'Attach' or 'Detach'.").format(action))
    return {"status": "success", "action": action, "enterprises": identification_names}
