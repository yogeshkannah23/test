import frappe
import pandas as pd
import json
import numpy as np
from functools import reduce

from strategy_custom_app.strategy_custom_app.api.geoserver import get_the_geospatial_data_section_wise


@frappe.whitelist()
def get_the_top_10(top_filter, start_date, end_date, municipality, section, parcel_number, based_on, based_list):
    if based_list:
        based_lists = json.loads(based_list)
    top_investion_section_wise = []

    if based_on == 'section_based_list':
        for geo in based_lists:
            munc, sec = geo.split(':')
            top_investion_section_wise.extend(get_top_details(top_filter, start_date, end_date, munc, sec, parcel_number))
        
        arr = np.array(top_investion_section_wise, dtype=object)
        if arr.size>0:
            result = arr[np.argsort(-arr[:, 2].astype(int))][:10]
            return result
        return []
    elif based_on == 'parcel_based_list':
        for geo in based_lists:
            munc, sec, par = geo.split(':')
            top_investion_section_wise.extend(get_top_details(top_filter, start_date, end_date, munc, sec, par))
        
        arr = np.array(top_investion_section_wise, dtype=object)
        if arr.size>0:
            result = arr[np.argsort(-arr[:, 2].astype(int))][:10]
            return result
        return []
    else:
        return get_top_details(top_filter, start_date, end_date, municipality, section, parcel_number)


def get_top_details(top_filter, start_date, end_date, municipality, section, parcel_number):
    if start_date and end_date:
        where_filter = f"AND Date(tc.creation) between '{start_date}' and '{end_date}'"
        if municipality:
            where_filter = where_filter + f"AND municipality='{municipality}'"
        if section:
            where_filter = where_filter + f"AND section='{section}'"
        if parcel_number:
            where_filter = where_filter + f"AND cadastral_parcel_number='{parcel_number}'"

    if top_filter == "top_10_investigator":
        role_filter = "WHERE th.role = 'Investigator' "
    elif top_filter == "top_10_supervisor":
        role_filter = "WHERE th.role = 'Supervisor' "
    elif top_filter == "top_10_agent":
        role_filter = "WHERE th.role = 'Investigator Assessment Agent' "
    else:
        role_filter = "WHERE th.role = 'SAID Chief' "


    data = frappe.db.sql(f"""
    SELECT te.email,  tc.name, tc.status, tc.section, tc.cadastral_parcel_number, 
    tc.region, tc.municipality
    FROM `tabCadastral Parcel` AS tc
    JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
    JOIN `tabUser` AS tu ON tu.name = te.email
    JOIN `tabHas Role` AS th ON te.email = th.parent
    {role_filter} {where_filter}
    GROUP BY te.email, tc.name 
    """, as_dict=1)

    df = pd.DataFrame([dict(i) for i in data])
    if not (df.empty):
        created_and_assigned_to_user = df.groupby('email').size().reset_index(name='survey_admin_created_and_assigned_to_user')
        carried_out_by_user = df[df['status'] == 'Complété'].groupby('email').size().reset_index(name='surveys_carried_out_by_user')
        sections = df.groupby('email')['section'].agg(lambda x: ', '.join((sorted(set(filter(None, map(str, x))))))).reset_index(name='section')
        df['parcel_number_with_cadastral'] = df['section']+'-'+df['cadastral_parcel_number']
        municipalities = df.groupby('email')['municipality'].agg(lambda x: ', '.join((sorted(set(filter(None, map(str, x))))))).reset_index(name='municipality')
        regions = df.groupby('email')['region'].agg(lambda x: ', '.join((sorted(set(filter(None, map(str, x))))))).reset_index(name='region')
        parcel_number_with_cadastral = df.groupby('email')['parcel_number_with_cadastral'].agg(lambda x: ', '.join(sorted(set(filter(None, map(str, x)))))).reset_index(name='parcel_number_with_cadastral')

        dfs = [created_and_assigned_to_user, carried_out_by_user, sections, parcel_number_with_cadastral, municipalities, regions]

        for df in dfs:
            df.sort_values("email", inplace=True)

        result = merge_in_chunks(dfs, chunk_size=2)
        
        result['section_more'] = result['section'].apply(lambda x: truncate_text(x))
        result['parcel_number_with_cadastral_more'] = result['parcel_number_with_cadastral'].apply(lambda x: truncate_text(x))
        result = result.sort_values(by=['surveys_carried_out_by_user'], ascending=False).head(10)
        result = result.fillna('')
        return result.values.tolist()
    return []


def merge_in_chunks(dfs, chunk_size=2):
    """
    Merge DataFrames in smaller chunks to reduce peak memory usage.
    
    Args:
        dfs (list): List of DataFrames to merge.
        chunk_size (int): Number of DataFrames to merge in each chunk.
    
    Returns:
        Merged DataFrame.
    """
    # Process in chunks of `chunk_size` DataFrames at a time
    result = dfs[0]
    for i in range(1, len(dfs), chunk_size):
        chunk = dfs[i:i+chunk_size]
        result = reduce(
            lambda left, right: pd.merge(left, right, on='email', how="inner"), 
            chunk, 
            result  # Start with the accumulated result
        )
        # Optional: Clear intermediate DataFrames to save memory
        for df in chunk:
            del df
    return result


def truncate_text(text):
    return text if len(text) <= 10 else text[:10] + "..."


@frappe.whitelist()
def total_investigation_detail(start_date, end_date, municipality, section, parcel_number, based_on, based_list):
    if based_list:
        based_lists = json.loads(based_list)
    total_investigation_detail_dict = {
        'investigation_carried_out_by_investigator': 0,
        'investigation_awaiting_verification_by_assessment_agent': 0,
        'investigation_valid_out_by_agent': 0,
        'investigation_rejected_by_supervisor': 0,
        'investigation_validated_by_supervisor': 0,
        'investigation_rejected_by_said_chief': 0,
        'investigation_validated_by_said_chief': 0
    }

    if based_on == 'section_based_list':
        for geo in based_lists:
            munc, sec = geo.split(':')
            extracted_investigation = get_total_investigation_detail(start_date, end_date, munc, sec, parcel_number)
            total_investigation_detail_dict['investigation_carried_out_by_investigator']+=extracted_investigation['investigation_carried_out_by_investigator']
            total_investigation_detail_dict['investigation_awaiting_verification_by_assessment_agent']+=extracted_investigation['investigation_awaiting_verification_by_assessment_agent']
            total_investigation_detail_dict['investigation_valid_out_by_agent']+=extracted_investigation['investigation_valid_out_by_agent']
            total_investigation_detail_dict['investigation_rejected_by_supervisor']+=extracted_investigation['investigation_rejected_by_supervisor']
            total_investigation_detail_dict['investigation_validated_by_supervisor']+=extracted_investigation['investigation_validated_by_supervisor']
            total_investigation_detail_dict['investigation_rejected_by_said_chief']+=extracted_investigation['investigation_rejected_by_said_chief']
            total_investigation_detail_dict['investigation_validated_by_said_chief']+=extracted_investigation['investigation_validated_by_said_chief']
            
        return total_investigation_detail_dict

    elif based_on == 'parcel_based_list':
        for geo in based_lists:
            munc, sec, par = geo.split(':')
            extracted_investigation = get_total_investigation_detail(start_date, end_date, munc, sec, par)
            total_investigation_detail_dict['investigation_carried_out_by_investigator']+=extracted_investigation['investigation_carried_out_by_investigator']
            total_investigation_detail_dict['investigation_awaiting_verification_by_assessment_agent']+=extracted_investigation['investigation_awaiting_verification_by_assessment_agent']
            total_investigation_detail_dict['investigation_valid_out_by_agent']+=extracted_investigation['investigation_valid_out_by_agent']
            total_investigation_detail_dict['investigation_rejected_by_supervisor']+=extracted_investigation['investigation_rejected_by_supervisor']
            total_investigation_detail_dict['investigation_validated_by_supervisor']+=extracted_investigation['investigation_validated_by_supervisor']
            total_investigation_detail_dict['investigation_rejected_by_said_chief']+=extracted_investigation['investigation_rejected_by_said_chief']
            total_investigation_detail_dict['investigation_validated_by_said_chief']+=extracted_investigation['investigation_validated_by_said_chief']
            
        return total_investigation_detail_dict
    else:
        return get_total_investigation_detail(start_date, end_date, municipality, section, parcel_number)


def get_total_investigation_detail(start_date, end_date, municipality, section, parcel_number):
    investigations = {}
    
    joins = ''

    if start_date and end_date:
        filters = f"WHERE (DATE(te.creation) BETWEEN '{start_date}' AND '{end_date}')"
        joins, extra_filters = set_filters(municipality, section, parcel_number)
        filters = filters + extra_filters


    investigations['investigation_carried_out_by_investigator'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` as te {joins}{filters}
    """, as_dict=1)[0]['COUNT(*)']


    if filters:
        filters = f"AND (DATE(te.creation) BETWEEN '{start_date}' AND '{end_date}')"
        joins, extra_filters = set_filters(municipality, section, parcel_number)
        filters = filters + extra_filters

    investigations['investigation_awaiting_verification_by_assessment_agent'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` as te {joins}
    WHERE te.status = 'Pending Verification'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_valid_out_by_agent'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` as te {joins}
    WHERE te.status = 'Pending Supervisor Validation'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_rejected_by_supervisor'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise`  as te {joins}
    WHERE te.status = 'Supervisor Rejected'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_validated_by_supervisor'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` as te {joins}
    WHERE te.status = 'Pending SAID Chief Approval'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_rejected_by_said_chief'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` as te {joins}
    WHERE te.status = 'SAID Cheif Rejected'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_validated_by_said_chief'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` as te {joins}
    WHERE te.status = 'Submitted'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    return investigations


def set_filters(municipality, section, parcel_number):
    joins = ''
    filters = ''

    if municipality or section or parcel_number:
        joins = f"join `tabCadastral Parcel` as tcp on tcp.name = te.cadastral_parent "

    if municipality:
        filters = filters + f" AND tcp.municipality = '{municipality}'"
    
    if section:
        filters = filters + f" AND tcp.section = '{section}'"

    if parcel_number:
        filters = filters + f" AND tcp.cadastral_parcel_number = '{parcel_number}'"
    
    return joins, filters

@frappe.whitelist()
def get_all_region():
    region_data = frappe.db.sql("""
    SELECT region FROM `tabMunicipality`
    """, as_dict=1)
    region_list = [i['region'] for i in region_data]
    return region_list



@frappe.whitelist()
def get_count_by_region(start_date, end_date, region):
    if start_date and end_date:
        filters = f"AND DATE(creation) BETWEEN '{start_date}' AND '{end_date}'"
    count_by_region = frappe.db.sql(f"""SELECT COUNT(*) FROM `tabCadastral Parcel`
                  WHERE region = "{region}" {filters}""", as_dict=1)[0]['COUNT(*)']
    return count_by_region

@frappe.whitelist()
def get_count_by_municipality(start_date, end_date, municipality):
    if start_date and end_date:
        filters = f"AND DATE(creation) BETWEEN '{start_date}' AND '{end_date}'"
    count_by_municipality = frappe.db.sql(f"""SELECT COUNT(*) FROM `tabCadastral Parcel`
                  WHERE municipality = "{municipality}" {filters}""", as_dict=1)[0]['COUNT(*)']
    return count_by_municipality

@frappe.whitelist()
def get_count_by_section(start_date, end_date, municipality, section):
    if start_date and end_date:
        filters = f"AND DATE(creation) BETWEEN '{start_date}' AND '{end_date}'"
    filters = f"AND section = '{section}'"
    count_by_municipality = frappe.db.sql(f"""SELECT COUNT(*) FROM `tabCadastral Parcel`
                  WHERE municipality = "{municipality}" {filters}""", as_dict=1)[0]['COUNT(*)']
    return count_by_municipality



@frappe.whitelist()
def mobile_dashboard(user, start_date, end_date):
    
    result = {}
    # Total cadastral parcel assigned
    result['cp_assigned'] = frappe.db.sql(f"""SELECT COUNT(DISTINCT tc.name) as count
        FROM `tabCadastral Parcel` AS tc
        JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
        JOIN `tabUser` AS tu ON tu.name = te.email
        JOIN `tabHas Role` AS th ON te.email = th.parent
        WHERE te.email = '{user}' 
        AND DATE(tc.creation) BETWEEN '{start_date}' AND '{end_date}'; """, as_dict=1)[0]['count']
    
    # Total cadastral parcel visited
    result['cp_visited'] = frappe.db.sql(f"""SELECT COUNT(DISTINCT tc.name) as count
        FROM `tabCadastral Parcel` AS tc
        JOIN `tabCadastral Emails` AS te ON te.parent = tc.name
        JOIN `tabUser` AS tu ON tu.name = te.email
        JOIN `tabHas Role` AS th ON te.email = th.parent
        WHERE te.email = '{user}' AND tc.status != 'À faire' 
        AND DATE(tc.creation) BETWEEN '{start_date}' AND '{end_date}';""", as_dict=1)[0]['count']
    
    # Total of investigations carried out
    result['enterprise_carried_out'] = frappe.db.sql(f"""SELECT COUNT(*) as count FROM `tabEnterprise`
                  WHERE (investigator_email = '{user}' or investigator_agent_email = '{user}' or 
                  supervisor_email = '{user}' or said_cheif_email = '{user}')
                  AND DATE(creation) BETWEEN '{start_date}' AND '{end_date}';""", as_dict=1)[0]['count']
    
    # Total of investigations validated by SAID Chiefs
    result['enterprise_validated_by_saidchiefs'] = frappe.db.sql(f"""SELECT COUNT(*) as count FROM `tabEnterprise`
                  WHERE (investigator_email = '{user}' or investigator_agent_email = '{user}' or
                  supervisor_email = '{user}' or said_cheif_email = '{user}')
                  AND status = 'Submitted' AND DATE(creation) 
                  BETWEEN '{start_date}' AND '{end_date}';""", as_dict=1)[0]['count']
    return result


@frappe.whitelist()
def get_seen_parcel_count():
    user = frappe.session.user
    query = """
        SELECT COUNT(*) AS seen_parcel_count
        FROM `tabCadastral Parcel`
        WHERE _seen LIKE %s
    """
    result = frappe.db.sql(query, ('%' + user + '%',), as_dict=True)
    return result[0].seen_parcel_count if result else 0
    
