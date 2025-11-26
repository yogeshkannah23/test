import frappe

@frappe.whitelist()
def get_sections_by_region(region=None, municipality=None):
    frappe.flags.ignore_csrf = True 
    sections = frappe.db.sql(f"""
       SELECT distinct section from `tabCadastral Parcel`
        where region = '{region}'
        and municipality = '{municipality}'
        """, as_dict=True)
    
    return {"data": [data['section'] for data in sections if data['section']]}


@frappe.whitelist()
def get_lots_by_region(region=None, municipality=None, sections=None):
    frappe.flags.ignore_csrf = True
    args = frappe.local.form_dict
    sections = frappe.db.sql(f"""
       SELECT distinct lots from `tabCadastral Parcel`
        where region = '{args.get('region')}'
        and municipality = '{args.get('municipality')}'
        and section = '{args.get('section')}'
        """, as_dict=True)
    
    return {"data": [data['lots'] for data in sections if data['lots']]}


@frappe.whitelist()
def get_ilots_by_region(region=None, municipality=None, sections=None, lots=None):
    frappe.flags.ignore_csrf = True
    args = frappe.local.form_dict
    sections = frappe.db.sql(f"""
       SELECT distinct ilots from `tabCadastral Parcel`
        where region = '{args.get('region')}'
        and municipality = '{args.get('municipality')}'
        and section = '{args.get('section')}'
        and lots = '{args.get('lot')}'
        """, as_dict=True)
    
    return {"data": [data['ilots'] for data in sections if data['ilots']]}

@frappe.whitelist()
def get_said_by_region():
    conditions = []
    values = {}
    filters = frappe.local.form_dict

        # Build WHERE conditions
    if filters.get("region"):
        conditions.append("region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipality"):
        conditions.append("municipality = %(municipality)s")
        values["municipality"] = filters.get("municipality")

    if filters.get("section"):
        conditions.append("section = %(section)s")
        values["section"] = filters.get("section")

    if filters.get("lot"):
        conditions.append("lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot"):
        conditions.append("ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    where_clause = " AND ".join(conditions) if conditions else "1=1"
    
    query = f"""
       SELECT distinct said from `tabCadastral Parcel`
        where  {where_clause}
        """
    saids = frappe.db.sql(query, values, as_dict=True)
    
    return {"data": [data['said'] for data in saids if data['said']]}

@frappe.whitelist()
def get_cadastral_parcels(filters=None, page=1, page_size=20):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    page = int(page)
    page_size = int(page_size)

    offset = (page - 1) * page_size

    conditions = []
    values = {}

    # Build WHERE conditions
    if filters.get("region"):
        conditions.append("region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipalities"):
        conditions.append("municipality = %(municipality)s")
        values["municipality"] = filters.get("municipalities")

    if filters.get("sections"):
        conditions.append("section = %(sections)s")
        values["sections"] = filters.get("sections")

    if filters.get("lot"):
        conditions.append("lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot"):
        conditions.append("ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # ---- Query total count ----
    total_query = f"""
        SELECT COUNT(*) AS total
        FROM `tabCadastral Parcel`
        WHERE {where_clause}
    """
    total = frappe.db.sql(total_query, values, as_dict=True)[0].total

    # ---- Query paginated data ----
    data_query = f"""
        SELECT 
            name, status, section, cadastral_parcel,
            cadastral_parcel_address, region, municipality, said
        FROM `tabCadastral Parcel`
        WHERE {where_clause}
        LIMIT {page_size} OFFSET {offset}
    """

    data = frappe.db.sql(data_query, values, as_dict=True)
    print("Length of data: ", len(data))
    return {
        "data": data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": -(-total // page_size)  
    }



@frappe.whitelist()
def get_enterprise(filters=None, page=1, page_size=20):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    page = int(page)
    page_size = int(page_size)

    offset = (page - 1) * page_size

    conditions = []
    values = {}

    # Build WHERE conditions
    if filters.get("region"):
        conditions.append("tcp.region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipalities"):
        conditions.append("tcp.municipality = %(municipality)s")
        values["municipality"] = filters.get("municipalities")

    if filters.get("sections"):
        conditions.append("tcp.section = %(sections)s")
        values["sections"] = filters.get("sections")

    if filters.get("lot"):
        conditions.append("tcp.lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot"):
        conditions.append("tcp.ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # # ---- Query total count ----
    total_query = f"""
        select COUNT(*) AS total from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        WHERE {where_clause}
    """
    total = frappe.db.sql(total_query, values, as_dict=True)[0].total

    # ---- Query paginated data ----
    data_query = f"""
        select te.name, te.status, tcp.section, tcp.cadastral_parcel,
        tcp.cadastral_parcel_address, tcp.region, tcp.municipality, tcp.said from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        WHERE {where_clause}
        LIMIT {page_size} OFFSET {offset}
    """

    data = frappe.db.sql(data_query, values, as_dict=True)
    print("Length of data: ", len(data))

    return {
        "data": data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": -(-total // page_size)  
    }


@frappe.whitelist()
def get_parcel_details():
    filters = frappe.local.form_dict
    if filters.get('parcel_id'):    
        data = frappe.db.sql(f"""
            select * from `tabCadastral Parcel` tcp
            where tcp.name = '{filters.get('parcel_id')}' 
        """, as_dict=True)

        return data[0] if data else []
    return None


@frappe.whitelist()
def get_attached_files():
    filters = frappe.local.form_dict
    if filters.get('parcel_id'):    
        data = frappe.db.sql(f"""
             SELECT file_name,file_type, is_private, file_url
            FROM `tabFile`
            WHERE attached_to_doctype = 'Cadastral Parcel'
            AND attached_to_name = '{filters.get('parcel_id')}' 
        """, as_dict=True)
        
        return data if data else []
    return None