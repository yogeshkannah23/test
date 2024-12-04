import frappe
import base64
from frappe.utils.file_manager import save_file
from frappe.utils import get_files_path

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


def upload_multiple_files(doc_type=None, doc_name=None, files=None):

    if not doc_type or not doc_name or not files:
        frappe.throw("Document Type, Document Name, and Files are required") 

    for file in files:
        file_name = file.get('file_name')
        file_data = file.get('file_data')

        if not file_name or not file_data:
            frappe.throw("File name and data are required")

        decoded_data = base64.b64decode(file_data)
        file_doc = save_file(file_name, decoded_data, doc_type, doc_name)
        frappe.db.commit()

    return {"message": "Files uploaded successfully", "doc_name": doc_name, "doc_type": doc_type}


def save_file(file_name, file_data, doc_type, doc_name):

    file_doc = frappe.get_doc({
        "doctype": "File",
        "file_name": file_name,
        "is_private": 0, 
        "attached_to_doctype": doc_type,
        "attached_to_name": doc_name,
    })
    file_doc.content = file_data
    file_doc.save()
    return file_doc

@frappe.whitelist()
def create_form(doc_type, doc_detail, files):
    """
    Custom API to create a form (document).

    Args:
        doc_type (str): The target DocType.
        doc_detail (dict): The doc_detail for the new document.

    Returns:
        dict: The newly created document.
    """
    try:
        if isinstance(doc_detail, str):
            doc_detail = frappe.parse_json(doc_detail)
        doc = frappe.get_doc({"doctype": doc_type, **doc_detail})
        doc.insert()
        frappe.db.commit()
        upload_multiple_files(doc_type, doc.name, files)
        return doc.as_dict()

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Custom Form API Error")
        return {"status_code": 400, "error": str(e)}