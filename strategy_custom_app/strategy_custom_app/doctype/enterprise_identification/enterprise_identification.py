# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class EnterpriseIdentification(Document):

	def validate(self):
		self.update_workflow_details()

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
