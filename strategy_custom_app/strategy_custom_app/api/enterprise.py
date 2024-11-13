import frappe

@frappe.whitelist()
def get_all_doctype_details(doctype_name, fields, filters):
    try:
        parent_data_list = frappe.get_all(doctype_name, fields=fields, filters=filters)
        data = []

        for parent in parent_data_list:
            doc = frappe.get_doc(doctype_name, parent.name)
            parent_data = doc.as_dict()

            for table_field in doc.meta.get_table_fields():
                child_table_name = table_field.fieldname
                parent_data[child_table_name] = [
                    child_row.as_dict() for child_row in getattr(doc, child_table_name)
                ]
            data.append(parent_data)

        return data
    except Exception as e:
        frappe.logger().error(f"Unable to fetch details for {doctype_name}: {e}")
        frappe.throw(f"Error fetching data for {doctype_name}.")