
import frappe
import base64
from frappe import _
from frappe.utils.file_manager import save_file
from frappe.utils import get_files_path
from frappe.exceptions import InvalidPhoneNumberError
from geopy.geocoders import Nominatim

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

def get_file(doc_name):
    files = frappe.get_list('File', fields=["*"], filters=[["attached_to_name", "=", doc_name]])
    seen_files = set()
    unique_files = [
        item for item in files
        if not (item.file_url in seen_files or seen_files.add(item.file_url))
    ]
    return unique_files


def create_doc(doctype, detail):
    try:
        if not doctype and not detail:
            frappe.throw("No doctype and details given")

        if isinstance(detail, str):
            detail = frappe.parse_json(detail)

        doc = frappe.get_doc({"doctype": doctype, **detail})

        if doctype == "Enterprise" and not doc.get("company_address"):
            df = doc.meta.get_field("company_address")
            if df:
                original_reqd = df.reqd
                df.reqd = 0
                doc.insert()
                df.reqd = original_reqd
                
            else:
                doc.insert()
        else:
            doc.insert()
        frappe.db.commit()
        if doctype == "Enterprise":
            if frappe.db.exists("Cadastral Parcel", doc.cadastral_parent):
                    frappe.db.set_value(
                        "Cadastral Parcel",
                        doc.cadastral_parent,
                        "status",
                        "Visitée(s)"
                    )
        elif doctype == "Enterprise Identification":
            if frappe.db.exists("Cadastral Parcel", doc.cadastral_parent):
                    frappe.db.set_value(
                        "Cadastral Parcel",
                        doc.cadastral_parent,
                        "status",
                        "Visitée(s)"
                    )
        return doc
    except InvalidPhoneNumberError as e:
        raise Exception(_(str(e)))


def update_doc(doctype, name, detail):
    if isinstance(detail, str):
        detail = frappe.parse_json(detail)
    doc = frappe.get_doc(doctype, name)
    doc.update(detail)
    doc.save()
    frappe.db.commit()
    return doc


def get_address(lat, long):
    geolocator = Nominatim(user_agent="strategy", timeout=60)
    location = geolocator.reverse((lat, long), exactly_one=True)
    address_details = location.raw.get('address', {})
    return location.address, address_details.get('state'), address_details.get('city') or address_details.get('town') or address_details.get('village')
