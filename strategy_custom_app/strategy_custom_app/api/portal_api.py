import frappe

@frappe.whitelist(allow_guest=True)
def get_sections_by_region(region, municipality):
    sections = frappe.db.sql(f"""
       SELECT distinct section from `tabCadastral Parcel`
        where region = '{region}'
        and municipality = '{municipality}'
        """, as_dict=True)
    
    return {"data": [data['section'] for data in sections if data['section']]}


@frappe.whitelist(allow_guest=True)
def get_lots_by_region(region, municipality, sections):
    sections = frappe.db.sql(f"""
       SELECT distinct lots from `tabCadastral Parcel`
        where region = '{region}'
        and municipality = '{municipality}'
        and section = '{sections}'
        """, as_dict=True)
    
    return {"data": [data['lots'] for data in sections if data['lots']]}


@frappe.whitelist(allow_guest=True)
def get_ilots_by_region(region, municipality, sections, lots):
    sections = frappe.db.sql(f"""
       SELECT distinct ilots from `tabCadastral Parcel`
        where region = '{region}'
        and municipality = '{municipality}'
        and section = '{sections}'
        and lots = '{lots}'
        """, as_dict=True)
    
    return {"data": [data['ilots'] for data in sections if data['ilots']]}


@frappe.whitelist(allow_guest=True)
def get_cadastral_parcels(filters=None, page=1, page_size=20):
    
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
