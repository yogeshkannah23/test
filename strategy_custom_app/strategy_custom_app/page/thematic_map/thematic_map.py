import frappe
import json

@frappe.whitelist()
def get_filtered_data(region=None, municipalities=None, sections=None, parcels=None,
                      parcel_status=None, assigned=None,economic_inactivity=None, start_date=None, end_date=None):

    if municipalities:
        municipalities = json.loads(municipalities)
    if sections:
        sections = json.loads(sections)
    if parcels:
        parcels = json.loads(parcels)
    if parcel_status:
        parcel_status = json.loads(parcel_status)
    if assigned:
        assigned = json.loads(assigned)

    filters = {}

    if region:
        filters["region"] = region
    if municipalities:
        filters["municipality"] = ("in", municipalities)
    if sections:
        filters["section"] = ("in", sections)
    if parcels:
        filters["name"] = ("in", parcels)
    if parcel_status:
        filters["status"] = ("in", parcel_status)
    if assigned:
        filters["assigned"] = ("in", assigned)
    if economic_inactivity:
        filters["is_absence_of_economic_activity"] = economic_inactivity

    if start_date and end_date:
        filters["creation"] = ["between", [start_date, end_date]]
        
    parcels_list = frappe.get_all("Cadastral Parcel", filters=filters, fields=["name","creation"])
    total = len(parcels_list)

    return {"total": total}
