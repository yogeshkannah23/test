import frappe
import json
from .constant import upload_multiple_files, save_file, create_doc, get_file, update_doc
from collections import defaultdict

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
    ent_filter=[]
    cas_filter=[]
    
    if filters!=None:
        filters = json.loads(filters)
        for f in filters:
            if f[0] == 'Cadastral Parcel':
                cas_filter.append(f[1:])
            else:
                ent_filter.append(f[1:])
    
    match_parcels=frappe.get_list('Cadastral Parcel',fields=fields,filters=cas_filter)
    parcel_map = {p['name']: p for p in match_parcels}
    name_list = list(parcel_map.keys())
    if name_list:
        ent_filter.append(["cadastral_parent", "in", name_list])
    match_enterprise_data=frappe.get_list(doctype_name,fields=fields,filters=ent_filter)

    for enterprise in match_enterprise_data:
        cadastral_name = enterprise.get("cadastral_parent")
        enterprise["cadastral_parent_details"] = parcel_map.get(cadastral_name)

    return match_enterprise_data



@frappe.whitelist()
def get_cadastral_parcel_user_seen_count(user):

    total_count = frappe.db.count("Cadastral Parcel")

    seen = frappe.db.count("Cadastral Parcel", {
        "_seen": ["like", f"%{user}%"]
    })

    not_seen = frappe.db.sql("""
        SELECT COUNT(*) FROM `tabCadastral Parcel`
        WHERE (_seen NOT LIKE %s or _seen is NULL)
    """, (f"%{user}%",))[0][0]

    return {
        "all": total_count,
        "seen": seen,
        "not_seen": not_seen
    }


@frappe.whitelist()
def get_cadastral_parcel_user_activity(user):
    conducted = frappe.db.sql("""
        SELECT COUNT(*) FROM (
            SELECT tc.name
            FROM `tabEnterprise` AS tp
            JOIN `tabCadastral Parcel` AS tc ON tp.cadastral_parent = tc.name
            JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
            WHERE te.email = %s
        ) AS grouped_results
    """, (user,))[0][0]


    visited = frappe.db.sql("""
        SELECT COUNT(*) FROM (
            SELECT tc.name
            FROM `tabEnterprise` AS tp
            JOIN `tabCadastral Parcel` AS tc ON tp.cadastral_parent = tc.name
            JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
            WHERE te.email = %s
            GROUP BY tc.name
        ) AS visited_grouped
    """, (user,))[0][0]


    return {
        "conducted": conducted,
        "visited": visited
    }


@frappe.whitelist()
def get_cadastral_visited_notvisited(user):
    visited_rows = frappe.db.sql("""
        SELECT tc.name, tc.region
        FROM `tabEnterprise` AS tp
        JOIN `tabCadastral Parcel` AS tc ON tp.cadastral_parent = tc.name
        JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
        WHERE te.email = %s
        GROUP BY tc.name
    """, (user,), as_dict=True)

    assigned_rows = frappe.db.sql("""
        SELECT tc.name, tc.region
        FROM `tabCadastral Parcel` AS tc
        JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
        WHERE te.email = %s
    """, (user,), as_dict=True)

    visited_by_region = defaultdict(set)
    for row in visited_rows:
        visited_by_region[row["region"]].add(row["name"])

    assigned_by_region = defaultdict(set)
    for row in assigned_rows:
        assigned_by_region[row["region"]].add(row["name"])

    result = {}
    for region in assigned_by_region:
        assigned_set = assigned_by_region[region]
        visited_set = visited_by_region.get(region, set())
        result[region] = {
            "total": len(assigned_set),
            "visited": len(visited_set),
            "not_visited": len(assigned_set - visited_set)
        }

    return result


@frappe.whitelist()
def get_cadastral_parcels():
    args = frappe.local.form_dict

    limit_start = args.get("limit_start", 0)
    try:
        limit_start = int(limit_start)
    except ValueError:
        limit_start = 0

    limit_page_length = args.get("limit_page_length")
    if limit_page_length != "*":
        try:
            limit_page_length = int(limit_page_length)
        except (ValueError, TypeError):
            limit_page_length = 0
    else:
        limit_page_length = None 

    order_by = args.get("order_by", "creation desc")

    filters = args.get("filters")
    if filters:
        try:
            filters = json.loads(filters)
        except Exception:
            filters = None  
    else:
        filters = None  

    query_kwargs = {
        "doctype": "Cadastral Parcel",
        "fields": ["*"],
        "order_by": order_by
    }

    if filters:
        query_kwargs["filters"] = filters

    if limit_page_length:
        query_kwargs["limit_start"] = limit_start
        query_kwargs["limit_page_length"] = limit_page_length

    parcels = frappe.get_all(**query_kwargs)

    for parcel in parcels:
        enterprise_identification_count = frappe.db.count("Enterprise Identification", {
            "cadastral_parent": parcel["name"]
        })

        enterprise_count = frappe.db.count("Enterprise", {
            "cadastral_parent": parcel["name"]
        })

        parcel["enterprise_identification_count"] = enterprise_identification_count
        parcel["enterprise_count"] = enterprise_count

    return parcels


