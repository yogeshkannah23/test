import frappe
from frappe import _
import pandas as pd
import json


@frappe.whitelist()
def get_cadastral_parcels(page=1, page_size=20):
    page = int(page)
    page_size = int(page_size)
    offset = (page - 1) * page_size

    data = frappe.db.get_all(
        "Cadastral Parcel",
        fields=["name as id", "assigned", "status", "municipality", 
                "creation as created", "cadastral_parcel_number as cadastral_parcel",
                "region", "section"],
        limit_start=offset,
        limit_page_length=page_size,
        order_by="creation desc"
    )

    total = frappe.db.count("Cadastral Parcel")

    return {
        "data": data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }


