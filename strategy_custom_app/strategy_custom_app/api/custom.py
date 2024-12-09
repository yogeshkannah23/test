import frappe
from .constant import upload_multiple_files, save_file, create_doc, get_file, update_doc


@frappe.whitelist()
def doctype(doctype, name=None, detail=None, files=None, fields=None, filters=None):
    """
    Custom API to create a form (document).

    Args:
        doctype (str): The target DocType.
        detail (dict): The detail for the new document.

    Returns:
        dict: The newly created document.
    """
    try:
        method = frappe.local.request.method.upper()
        if method.upper() == "GET":
            return get_documents(doctype, fields, filters)
        elif method.upper() == "POST":
            return create_document(doctype, detail, files)
        elif method.upper() == "PUT":
            return update_document(doctype, name, detail, files)
        else:
            frappe.throw(f"Unsupported method: {method}")
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Form API Error")
        frappe.throw("Invalid request")


def create_document(doctype, detail, files):
    try:
        doc = create_doc(doctype, detail)
        data = doc.as_dict()
        if files:
            upload_multiple_files(doctype, doc.name, files)
        data['files']=get_file(data.get('name'))
        return data

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create document API Error")
        frappe.throw(e)
    

def get_documents(doctype_name, fields, filters):
    try:
        parent_data_list = frappe.get_list(doctype_name, fields=fields, filters=filters)
        data = []

        for parent in parent_data_list:
            doc = frappe.get_doc(doctype_name, parent.name)
            parent_data = doc.as_dict()

            for table_field in doc.meta.get_table_fields():
                child_table_name = table_field.fieldname
                parent_data[child_table_name] = [
                    child_row.as_dict() for child_row in getattr(doc, child_table_name)
                ]

            files = get_file(doc.name)
            parent_data['files'] = files

            data.append(parent_data)

        return data
    except Exception as e:
        frappe.logger().error(f"Unable to fetch details for {doctype_name}: {e}")
        frappe.throw(f"Error fetching data for {doctype_name}.")

def update_document(doctype,  name, detail, files):
    try:
        if isinstance(detail, str):
            detail = frappe.parse_json(detail)

        doc = update_doc(doctype, name, detail)
        
        if files:
            upload_multiple_files(doctype, name, files)
        result = doc.as_dict()
        result['files'] = get_file(name)
        
        return result

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Custom Form API Error")
        frappe.throw(f"Error Updating data for {doctype}.")