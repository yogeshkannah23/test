# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _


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
					WHERE tei.cadastral_parent = '{self.cadastral_parent}' AND tei.name_or_trade_name = '{self.name_or_trade_name}' 
			""")

			if enterprises_identification:
				frappe.throw(_("The 'Name or Trade Name' already exists for this enterprise identification under the given cadastral parcel."))

