import frappe
import json
from .constant import upload_multiple_files, save_file, create_doc, get_file, update_doc
import pandas as pd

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
    if doctype == "Enterprise":
        cadastral_parent = detail.get("cadastral_parent")
        if cadastral_parent:
            said = frappe.db.get_value("Cadastral Parcel", cadastral_parent, "said")
            if said:
                detail["said"] = said
        if detail.get("identification_name"):
            frappe.db.set_value(
                "Enterprise Identification",
                detail["identification_name"],
                "converted_to_enterprise",
                "Oui"
            )

    if doctype == "Enterprise Identification":
        cadastral_parent = detail.get("cadastral_parent")
        if cadastral_parent:
            said = frappe.db.get_value("Cadastral Parcel", cadastral_parent, "said")
            if said:
                detail["said"] = said
                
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


@frappe.whitelist(allow_guest=True)
def enterprise_with_cadastrals_v2(doctype, fields=None, filters=None):
    """
    Optimized Custom API to get enterprise with cadastrals.

    Args:
        doctype (str): The target DocType.
        detail (dict): The detail for the new document.

    Returns:
        dict: The newly created document.
    """

    method = frappe.local.request.method.upper()
    if method.upper() == "GET":
        return get_documents_with_cadastrals_v2(doctype, fields, filters)
    

def get_documents_with_cadastrals_v2(doctype_name, fields, filters):
    user = frappe.session.user

    parcels_data = frappe.db.sql("""
    SELECT name FROM `tabCadastral Parcel`
    """, as_list=True)

    parcels_df = pd.DataFrame(parcels_data, columns=["parcel"])

    if user == "Administrator":
        allowed_parcels = set(parcels_df["parcel"])
    else:
        email_parcels = frappe.db.sql("""
            SELECT parent FROM `tabCadastral Emails`
            WHERE email = %s
        """, (user,), as_list=True)

        email_df = pd.DataFrame(email_parcels, columns=["parcel"])
        allowed_parcels = set(email_df["parcel"])

    if not allowed_parcels:
        return []
    
    ent_filter, cas_filter = [], []
    if filters:
        for f in json.loads(filters):
            (cas_filter if f[0] == "Cadastral Parcel" else ent_filter).append(f[1:])

    if not fields:
        fields = ["*"]
    else:
        fields = json.loads(fields) if isinstance(fields, str) else fields

    ent_cols = frappe.db.get_table_columns(doctype_name)
    cp_cols = frappe.db.get_table_columns("Cadastral Parcel")

    if fields == ["*"]:
        ent_sql = ", ".join([f"e.`{c}`" for c in ent_cols])
        cp_sql = ", ".join([f"cp.`{c}` AS cp_{c}" for c in cp_cols])
    else:
        ent_sql = ", ".join([f"e.`{f}`" for f in fields if f in ent_cols]) or "e.name"
        cp_sql = ", ".join([f"cp.`{f}` AS cp_{f}" for f in fields if f in cp_cols])

    select_sql = f"{ent_sql}, {cp_sql}" if cp_sql else ent_sql

    def build_where(prefix, flist):
        clauses, params = [], []
        for field, op, val in flist:
            op_low = op.lower()
            if op_low == "in":
                placeholders = ", ".join(["%s"] * len(val))
                clauses.append(f"{prefix}`{field}` IN ({placeholders})")
                params.extend(val)
            elif op_low == "between":
                clauses.append(f"{prefix}`{field}` BETWEEN %s AND %s")
                params.extend(val)
            else:
                clauses.append(f"{prefix}`{field}` {op} %s")
                params.append(val)
        return " AND ".join(clauses) or "1=1", params

    ent_where, ent_params = build_where("e.", ent_filter)
    cas_where, cas_params = build_where("", cas_filter)

    allowed_placeholders = ", ".join(["%s"] * len(allowed_parcels))
    parcel_filter_sql = f"cp.name IN ({allowed_placeholders})"
    parcel_filter_params = list(allowed_parcels)

    sql = f"""
        SELECT {select_sql}
        FROM `tab{doctype_name}` e
        LEFT JOIN `tabCadastral Parcel` cp ON cp.name = e.cadastral_parent
        WHERE {ent_where}
        AND cp.name IN (
            SELECT name FROM `tabCadastral Parcel`
            WHERE {cas_where}
        )
        AND {parcel_filter_sql}
    """

    params = tuple(ent_params + cas_params + parcel_filter_params)

    rows = frappe.db.sql(sql, params, as_dict=True)

    result = []
    for r in rows:
        ent, cp = {}, {}
        for k, v in r.items():
            if k.startswith("cp_"):
                cp[k[3:]] = v
            else:
                ent[k] = v
        if cp:
            ent["cadastral_parent_details"] = cp
        result.append(ent)

    return result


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
    enterprise_data = frappe.db.sql("""
        SELECT name, cadastral_parent FROM `tabEnterprise`
    """, as_list=True)

    enterprise_idn_data = frappe.db.sql("""
        SELECT name, cadastral_parent FROM `tabEnterprise Identification`
    """, as_list=True)

    parcels_data = frappe.db.sql("""
        SELECT name, is_absence_of_economic_activity FROM `tabCadastral Parcel`
    """, as_list=True)

    enterprise_df = pd.DataFrame(enterprise_data, columns=["enterprise", "cadastral_parent"])
    idn_df = pd.DataFrame(enterprise_idn_data, columns=["idn", "cadastral_parent"])
    parcels_df = pd.DataFrame(parcels_data, columns=["parcel", "is_absence"])

    if user == "Administrator":
        assigned_df = parcels_df.copy()
    else:
        email_parcels = frappe.db.sql("""
            SELECT parent FROM `tabCadastral Emails`
            WHERE email = %s
        """, (user,), as_list=True)

        email_df = pd.DataFrame(email_parcels, columns=["parcel"])
        assigned_df = parcels_df[parcels_df["parcel"].isin(email_df["parcel"])].copy()

    if assigned_df.empty:
        return {
            "conducted": 0,
            "visited": 0
        }
    assigned_enterprise = enterprise_df[enterprise_df["cadastral_parent"].isin(assigned_df["parcel"])].shape[0] 
    assigned_idn_id = idn_df[idn_df["cadastral_parent"].isin(assigned_df["parcel"])].shape[0]
    conducted = assigned_enterprise + assigned_idn_id

    visited_parcels = pd.concat([
        enterprise_df[["cadastral_parent"]],
        idn_df[["cadastral_parent"]]
    ]).drop_duplicates()

    assigned_df["visited"] = (
        assigned_df["parcel"].isin(visited_parcels["cadastral_parent"])
        | (assigned_df["is_absence"] == "Yes")
    )

    visited = assigned_df[assigned_df["visited"]]["parcel"].nunique()

    return {
        "conducted": conducted,
        "visited": visited
    }


@frappe.whitelist()
def get_cadastral_visited_notvisited(user):
    result = {}
    enterprise_data=frappe.db.sql("""
        SELECT name,cadastral_parent
        FROM `tabEnterprise`
        """,  as_list=True)
    
    enterprise_idn_data = frappe.db.sql("""
        SELECT name, cadastral_parent
        FROM `tabEnterprise Identification`
    """, as_list=True)

    parcels_data = frappe.db.sql("""
        SELECT name, region, is_absence_of_economic_activity
        FROM `tabCadastral Parcel`
    """, as_list=True)

    if not parcels_data:
        return {}

    parcels_df = pd.DataFrame(parcels_data, columns=["parcel", "region", "is_absence"])

    if user == "Administrator":
        assigned_df = parcels_df.copy()
    else:
        assigned_parents = frappe.db.sql("""
            SELECT parent
            FROM `tabCadastral Emails`
            WHERE email = %s
        """, (user,), as_list=True)

        if not assigned_parents:
            return {}

        assigned_parents_df = pd.DataFrame(assigned_parents, columns=["parcel"])
        assigned_df = parcels_df[parcels_df["parcel"].isin(assigned_parents_df["parcel"])].copy()

        if assigned_df.empty:
            return {}

    enterprise_df = pd.DataFrame(enterprise_data, columns=["name", "cadastral_parent"])
    idn_df = pd.DataFrame(enterprise_idn_data, columns=["name", "cadastral_parent"])

    visited_parcels_df = pd.concat([
        enterprise_df[["cadastral_parent"]],
        idn_df[["cadastral_parent"]]
    ]).drop_duplicates()

    assigned_df = assigned_df.drop_duplicates()

    assigned_df["visited"] = (assigned_df["parcel"].isin(visited_parcels_df["cadastral_parent"])
        | (assigned_df["is_absence"] == "Yes")
    )

    region_stats = (
        assigned_df.groupby("region")
        .agg(
            total=("parcel", "nunique"),
            visited=("visited", "sum")
        )
        .reset_index()
    )
    region_stats["not_visited"] = region_stats["total"] - region_stats["visited"]

    for _, row in region_stats.iterrows():
        result[row["region"]] = {
            "total": int(row["total"]),
            "visited": int(row["visited"]),
            "not_visited": int(row["not_visited"])
        }
    return result


@frappe.whitelist()
def get_cadastral_parcels_by_user():
    args = frappe.local.form_dict

    limit_start = args.get("limit_start", 0)
    try:
        limit_start = int(limit_start)
    except ValueError:
        limit_start = 0

    limit_page_length = args.get("limit_page_length")
    if limit_page_length == "*":
        limit_page_length = None
    else:
        try:
            limit_page_length = int(limit_page_length)
        except (ValueError, TypeError):
            limit_page_length = 5

    order_by = args.get("order_by", "creation desc")

    filters = args.get("filters")
    if filters:
        try:
            filters = json.loads(filters)
        except Exception:
            filters = None
    else:
        filters = {}

    fields = args.get("fields")
    if fields:
        try:
            fields = json.loads(fields) if isinstance(fields, str) else fields
        except Exception:
            fields = ["*"]
    else:
        fields = ["*"]

    user = args.get("user")
    visited_flag = args.get("visited", "").lower()
    region = args.get("region")
    said = args.get("said")

    if not user:
        return {}

    # fetch assigned parcels
    if user == "Administrator":
        assigned_parcel_names_data = frappe.db.sql("SELECT name FROM `tabCadastral Parcel`", as_list=True)
    else:
        assigned_parcel_names_data = frappe.db.sql("""
            SELECT parent FROM `tabCadastral Emails` WHERE email = %s
        """, (user,), as_list=True)

    assigned_parcel_names = [row[0] for row in assigned_parcel_names_data]

    if not assigned_parcel_names and user != "Administrator":
        return {}

    # WHERE clause + params
    where_clauses = []
    sql_params = []

    where_clauses.append("name IN ({})".format(", ".join(["%s"] * len(assigned_parcel_names))))
    sql_params.extend(assigned_parcel_names)

    if filters:
        if isinstance(filters, list):
            for f in filters:
                if isinstance(f, list) and len(f) == 3:
                    field, operator, value = f
                    op_lwr = operator.lower()
                    if op_lwr == "in":
                        if not value:
                            where_clauses.append("1=0")
                        else:
                            where_clauses.append(f"{field} IN ({', '.join(['%s'] * len(value))})")
                            sql_params.extend(value)
                    elif op_lwr == "between":
                        if isinstance(value, (list, tuple)) and len(value) == 2:
                            where_clauses.append(f"DATE({field}) BETWEEN %s AND %s")
                            sql_params.extend(value)
                    else:
                        where_clauses.append(f"{field} {operator} %s")
                        sql_params.append(value)
        elif isinstance(filters, dict):
            for key, val in filters.items():
                where_clauses.append(f"{key} = %s")
                sql_params.append(val)
    
    if said:
        said = eval(said)
        if len(said) > 0:
            placeholders = ", ".join(["%s"] * len(said))
            where_clauses.append(f"said IN ({placeholders})")
            sql_params.extend(said)

    where_clause = " AND ".join(where_clauses)

    all_columns = frappe.db.get_table_columns("Cadastral Parcel")
    select_fields = "*" if fields == ["*"] else ", ".join([f for f in fields if f in all_columns])

    # query parcels
    parcel_query = f"""
        SELECT {select_fields}
        FROM `tabCadastral Parcel`
        WHERE {where_clause}
    """

    assigned_data = frappe.db.sql(parcel_query, sql_params, as_list=True)
    if not assigned_data:
        return {}

    result_columns = fields if fields != ["*"] else all_columns
    assigned_df = pd.DataFrame(assigned_data, columns=result_columns)

    # region filter
    if region and "region" in assigned_df.columns:
        assigned_df = assigned_df[assigned_df["region"] == region].copy()

    # visited logic
    visited_from_enterprise = frappe.db.sql("""SELECT DISTINCT cadastral_parent FROM `tabEnterprise`""", as_list=True)
    visited_from_identification = frappe.db.sql("""SELECT DISTINCT cadastral_parent FROM `tabEnterprise Identification`""", as_list=True)

    visited_names = {row[0] for row in visited_from_enterprise + visited_from_identification if row[0]}

    assigned_df["__is_visited"] = (
        assigned_df["name"].isin(visited_names)
        | (assigned_df["is_absence_of_economic_activity"] == "Yes")
    )

    if visited_flag == "true":
        assigned_df = assigned_df[assigned_df["__is_visited"] == True].copy()
    elif visited_flag == "false":
        assigned_df = assigned_df[assigned_df["__is_visited"] == False].copy()

    # enterprise counts
    enterprise_counts_df = pd.DataFrame(
        frappe.db.sql("""
            SELECT cadastral_parent, COUNT(*) 
            FROM `tabEnterprise`
            GROUP BY cadastral_parent
        """, as_list=True),
        columns=["name", "enterprise_count"]
    )

    enterprise_id_counts_df = pd.DataFrame(
        frappe.db.sql("""
            SELECT cadastral_parent, COUNT(*) 
            FROM `tabEnterprise Identification`
            GROUP BY cadastral_parent
        """, as_list=True),
        columns=["name", "enterprise_identification_count"]
    )

    assigned_df = assigned_df.merge(enterprise_counts_df, on="name", how="left")
    assigned_df = assigned_df.merge(enterprise_id_counts_df, on="name", how="left")

    assigned_df["enterprise_count"] = assigned_df["enterprise_count"].fillna(0).astype(int)
    assigned_df["enterprise_identification_count"] = assigned_df["enterprise_identification_count"].fillna(0).astype(int)

    # assigned_df.drop(columns=["__is_visited"], inplace=True, errors="ignore")

    # attachments
    if not assigned_df.empty:
        file_data = frappe.db.sql("""
            SELECT attached_to_name, file_url
            FROM `tabFile`
            WHERE attached_to_doctype = 'Cadastral Parcel'
            AND attached_to_name IN %(names)s
        """, {"names": tuple(assigned_df["name"].tolist())}, as_list=True)
    else:
        file_data = []

    if file_data:
        file_df = pd.DataFrame(file_data, columns=["attached_to_name", "file_url"])
        attachment_group = file_df.groupby("attached_to_name")["file_url"].apply(list).reset_index()
        attachment_group.rename(columns={"attached_to_name": "name", "file_url": "attachments"}, inplace=True)
        assigned_df = assigned_df.merge(attachment_group, on="name", how="left")
        assigned_df["attachments"] = assigned_df["attachments"].apply(lambda x: x if isinstance(x, list) else [])
    else:
        assigned_df["attachments"] = [[] for _ in range(len(assigned_df))]

    # Apply filters
    is_absence_of_economic_activity = args.get('is_absence_of_economic_activity')
    enterprise = args.get('enterprise')
    enterprise_identification = args.get('enterprise_identification')
 
    mask = pd.Series([True] * len(assigned_df))


    # Filter 1: enterprise identification count >=1
    if enterprise_identification is not None:
        if int(enterprise_identification) == 1:
            mask &= (assigned_df["enterprise_identification_count"] >= 1)
        else:
            mask &= (assigned_df["enterprise_identification_count"] == 0)

    # Filter 2: enterprise count >=1
    if enterprise is not None:
        if int(enterprise) == 1:
            mask &= (assigned_df["enterprise_count"] >= 1)
        else:
            mask &= (assigned_df["enterprise_count"] == 0)
        

    # Filter 3: absence of economic activity
    if is_absence_of_economic_activity is not None:
        if is_absence_of_economic_activity == "Yes":
            mask &= (assigned_df["is_absence_of_economic_activity"] == is_absence_of_economic_activity)
        else:
            mask &= (
                (assigned_df["is_absence_of_economic_activity"] == is_absence_of_economic_activity)
                | (assigned_df["is_absence_of_economic_activity"].isna())
                | (assigned_df["is_absence_of_economic_activity"] == "")
            )

    assigned_df = assigned_df[mask]
    total = len(assigned_df)
    to_visit_count = assigned_df[assigned_df["__is_visited"]==False]
    visited_count = assigned_df[assigned_df["__is_visited"]==True]

    # ============================
    # APPLY PAGINATION LAST
    # ============================
    if limit_page_length is not None:
        assigned_df = assigned_df.iloc[limit_start : limit_start + limit_page_length]
    elif limit_start > 0:
        assigned_df = assigned_df.iloc[limit_start:]

    return {
        "total_count": total,
        "data": assigned_df.to_dict(orient="records"),
        "to_visit_count": len(to_visit_count),
        "visited_count":len(visited_count),
        "cp_total": total
        }


@frappe.whitelist()
def get_section_by_current_user():
    user = frappe.session.user
    parcels_data = frappe.db.sql("""
        SELECT name, municipality , section FROM `tabCadastral Parcel`
    """, as_list=True)
    parcels_df = pd.DataFrame(parcels_data, columns=["parcel", "region","municipality"])
    if user == "Administrator":
        assigned_df = parcels_df.copy()
    else:
        email_parcels = frappe.db.sql("""
            SELECT parent FROM `tabCadastral Emails`
            WHERE email = %s
        """, (user,), as_list=True)

        email_df = pd.DataFrame(email_parcels, columns=["parcel"])
        assigned_df = parcels_df[parcels_df["parcel"].isin(email_df["parcel"])].copy()

    if assigned_df.empty:
        return {}
    region_sections = {}
    for region, group in assigned_df.groupby("region"):
        sections_list = group["municipality"].dropna().tolist()  
        region_sections[region] = sorted(list(set(sections_list)))

    return region_sections
    

    

