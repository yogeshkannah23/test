import frappe
import json
from .constant import upload_multiple_files, save_file, create_doc, get_file, update_doc

from datetime import datetime, timezone
import pytz
logger = frappe.logger(with_more_info=True)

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

    method = frappe.local.request.method.upper()
    if method.upper() == "GET":
        return get_documents(doctype, fields, filters)
    elif method.upper() == "POST":
        return create_document(doctype, detail, files)
    elif method.upper() == "PUT":
        return update_document(doctype, name, detail, files)
    else:
        frappe.throw(f"Unsupported method: {method}")



def create_document(doctype, detail, files):
    doc = create_doc(doctype, detail)
    data = doc.as_dict()
    if files:
        upload_multiple_files(doctype, doc.name, files)
    data['files']=get_file(data.get('name'))
    return data

    

def get_documents(doctype_name, fields, filters=[]):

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

def update_document(doctype,  name, detail, files):

    if isinstance(detail, str):
        detail = frappe.parse_json(detail)

    doc = update_doc(doctype, name, detail)
    
    if files:
        upload_multiple_files(doctype, name, files)
    result = doc.as_dict()
    result['files'] = get_file(name)
    
    return result


@frappe.whitelist(allow_guest=True)
def oauth_interspection_endpoint(token):
    is_active = False
    try:
        exp_time, user = frappe.db.get_value("OAuth Bearer Token", filters=['name', '=', token], fieldname=['expiration_time', 'user'])
        if exp_time:
            tz = pytz.timezone("Africa/Abidjan")
            if user:
                tz_str = frappe.db.get_value('User', filters=['name', '=', user], fieldname=['time_zone'])
                if tz_str:
                    tz = pytz.timezone(tz_str)
            aware_datetime = tz.localize(exp_time)
            utc_datetime = aware_datetime.astimezone(pytz.utc)
            current_utc_time = datetime.now(timezone.utc)
            is_active = utc_datetime>=current_utc_time

    except Exception as e:
        logger.error("Oauth Barear token fetching error..")
    
    return {"active": is_active}
        

@frappe.whitelist(allow_guest=True)
def enterprise_with_cadastrals(doctype, fields=None, filters=None):
    """
    Custom API to get enterprise with cadastrals.

    Args:
        doctype (str): The target DocType.
        detail (dict): The detail for the new document.

    Returns:
        dict: The newly created document.
    """

    method = frappe.local.request.method.upper()
    if method.upper() == "GET":
        return get_documents_with_cadastrals(doctype, fields, filters)


def get_documents_with_cadastrals(doctype_name, fields, filters):

    parent_data_list = frappe.get_list(doctype_name, fields=fields, filters=filters)
    data = []
    temp_fields = json.loads(fields)
    temp_fields.append('cadastral_parent')
    for parent in parent_data_list:
        doc = frappe.get_doc(doctype_name, parent.name)

        parent_data = {key: doc.get(key) for key in temp_fields if key in doc.as_dict()}
        parent_data['cadastral_parent_details'] = frappe.get_list('Cadastral Parcel', fields, filters=[['name', '=', parent_data.get('cadastral_parent')]])
        data.append(parent_data)

    return data