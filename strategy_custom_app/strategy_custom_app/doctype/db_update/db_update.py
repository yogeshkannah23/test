# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class DBUpdate(Document):
	def validate(self):
		try:
			if self.code:
				eval(self.code)  
				self.status = 'Completed'
		except Exception:
			self.status = 'Failed'
			self.details = frappe.get_traceback()
