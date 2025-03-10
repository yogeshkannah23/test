import frappe
import pandas as pd
from functools import reduce

from strategy_custom_app.strategy_custom_app.api.geoserver import get_the_geospatial_data_section_wise


@frappe.whitelist()
def get_the_top_10(top_filter, start_date, end_date):

    if start_date and end_date:
        where_filter = f"AND Date(tc.creation) between '{start_date}' and '{end_date}'"
    if top_filter == "top_10_investigator":
        role_filter = "WHERE th.role = 'Investigator' "
    elif top_filter == "top_10_supervisor":
        role_filter = "WHERE th.role = 'Supervisor' "
    elif top_filter == "top_10_agent":
        role_filter = "WHERE th.role = 'Investigator Assessment Agent' "
    else:
        role_filter = "WHERE th.role = 'SAID Chief' "


    data = frappe.db.sql(f"""
    SELECT te.email,  tc.name, tc.status, tc.section, tc.cadastral_parcel_number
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
        parcel_number_with_cadastral = df.groupby('email')['parcel_number_with_cadastral'].agg(lambda x: ', '.join(sorted(set(filter(None, map(str, x)))))).reset_index(name='parcel_number_with_cadastral')

        # created_and_assigned_to_user.drop(columns=['name'], inplace=True)
        # carried_out_by_user.drop(columns=['name'], inplace=True)
        # sections.drop(columns=['name'], inplace=True)
        # parcel_number_with_cadastral.drop(columns=['name'], inplace=True)

        dfs = [created_and_assigned_to_user, carried_out_by_user, sections, parcel_number_with_cadastral]

        for df in dfs:
            df.sort_values("email", inplace=True)

        result = merge_in_chunks(dfs, chunk_size=2)


        # merged_df = created_and_assigned_to_user.merge(carried_out_by_user, on='email', how='inner')
        # merged_df = merged_df.merge(sections, on='email', how='inner')
        # merged_df = merged_df.merge(parcel_number_with_cadastral, on='email', how='inner')
        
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
def total_investigation_detail(start_date, end_date):
    investigations = {}
    
    if start_date and end_date:
        filters = f"WHERE DATE(creation) BETWEEN '{start_date}' AND '{end_date}'"
    investigations['investigation_carried_out_by_investigator'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise` {filters}
    """, as_dict=1)[0]['COUNT(*)']
    if filters:
        filters = f"AND DATE(creation) BETWEEN '{start_date}' AND '{end_date}'"


    investigations['investigation_valid_out_by_agent'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise`
    WHERE status = 'Pending Supervisor Validation'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_rejected_by_supervisor'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise`
    WHERE status = 'Supervisor Rejected'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_validated_by_supervisor'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise`
    WHERE status = 'Pending SAID Chief Approval'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_rejected_by_said_chief'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise`
    WHERE status = 'SAID Cheif Rejected'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    investigations['investigation_validated_by_said_chief'] = frappe.db.sql(f"""
    SELECT COUNT(*) FROM `tabEnterprise`
    WHERE status = 'Submitted'  {filters}
    """, as_dict=1)[0]['COUNT(*)']
    return investigations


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
    
    