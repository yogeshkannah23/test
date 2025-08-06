import frappe
import pandas as pd
import json
import numpy as np
from functools import reduce
import csv
from io import StringIO
from datetime import datetime
from frappe import _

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

    enterprise_data = frappe.db.sql("""
        SELECT name, cadastral_parent
        FROM `tabEnterprise`
        WHERE DATE(creation) BETWEEN %s AND %s
    """, (start_date, end_date), as_list=True)

    enterprise_idn_data = frappe.db.sql("""
        SELECT name, cadastral_parent
        FROM `tabEnterprise Identification`
        WHERE DATE(creation) BETWEEN %s AND %s
    """, (start_date, end_date), as_list=True)                         

    parcels_in_range = frappe.db.sql("""
        SELECT name,is_absence_of_economic_activity
        FROM `tabCadastral Parcel`
        WHERE DATE(creation) BETWEEN %s AND %s
    """, (start_date, end_date), as_list=True)

    if not parcels_in_range:
        return {}

    parcels_df = pd.DataFrame(parcels_in_range, columns=["parcel", "is_absence"])

    if user == "Administrator":
        assigned_df = parcels_df.copy()
    else:
        email_parcels = frappe.db.sql("""
            SELECT parent
            FROM `tabCadastral Emails`
            WHERE email = %s
        """, (user,), as_list=True)

        if not email_parcels:
            return {}

        email_df = pd.DataFrame(email_parcels, columns=["parcel"])
        assigned_df = parcels_df[parcels_df["parcel"].isin(email_df["parcel"])].copy()

        if assigned_df.empty:
            return {}

    enterprise_df = pd.DataFrame(enterprise_data, columns=['name', 'cadastral_parent'])

    idn_df = pd.DataFrame(enterprise_idn_data, columns=['name', 'cadastral_parent'])

    visited_parcels = pd.concat([
        enterprise_df[['cadastral_parent']],
        idn_df[['cadastral_parent']]
    ]).drop_duplicates()

    assigned_df = assigned_df.drop_duplicates()

    assigned_df["visited"] = (assigned_df["parcel"].isin(visited_parcels["cadastral_parent"])
        | (assigned_df["is_absence"] == "Yes")
    )
    result['cp_assigned'] = assigned_df['parcel'].nunique()
    result['cp_visited'] = assigned_df[assigned_df['visited']]['parcel'].nunique()

    merged_df = enterprise_df.merge(
        assigned_df,
        left_on='cadastral_parent',
        right_on='parcel',
        how='inner'
    )
    # Total enterprises carried out
    result['enterprise_carried_out'] = merged_df['name'].nunique()

    if user == "Administrator":
        validation_query = """
            SELECT COUNT(*) as count FROM `tabEnterprise`
            WHERE status = 'Submitted'
            AND DATE(creation) BETWEEN %s AND %s
        """
        validation_count = frappe.db.sql(validation_query, (start_date, end_date), as_dict=1)[0]['count']
    else:
        validation_query = """
            SELECT COUNT(*) as count FROM `tabEnterprise`
            WHERE (investigator_email = %(user)s OR investigator_agent_email = %(user)s OR
                   supervisor_email = %(user)s OR said_cheif_email = %(user)s)
              AND status = 'Submitted'
              AND DATE(creation) BETWEEN %(start_date)s AND %(end_date)s
        """
        validation_count = frappe.db.sql(validation_query, {
            "user": user,
            "start_date": start_date,
            "end_date": end_date
        }, as_dict=1)[0]['count']

    result['enterprise_validated_by_saidchiefs'] = validation_count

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
    

@frappe.whitelist()
def get_personal_data(start_date, end_date, page=1, records_per_page=10, region=None, municipality=None, based_on=None, based_list=None, said_emails=None, said_names=None):
    try:
        offset = (int(page) - 1) * int(records_per_page)

        user_email = frappe.session.user
        user_doc = frappe.get_doc("User", user_email)
        current_email = user_doc.name
            
        is_admin = (
            current_email == 'Administrator' or
            frappe.db.exists("Has Role", {"parent": current_email, "role": "Survey Admin"})
        )
        allowed_parents = None if is_admin else [row.parent for row in frappe.db.sql("""
            SELECT DISTINCT parent
            FROM `tabCadastral Emails`
            WHERE email = %s
        """, (current_email,), as_dict=True)]

        if not allowed_parents and not is_admin:
            return {"data": [], "total": 0}

        query = """
            SELECT 
                tp.name AS enterprise_name,
                tc.region AS Region,
                tc.municipality AS Commune,
                tp.said_cheif_name AS NameofSAID,
                tc.said AS SAID,
                tc.section AS Section,
                tp.cadastral_parcel AS Plot,
                tp.ncc_tan AS NCC,
                tp.name_or_business_name AS Company_name,
                lf.libel AS Legal_Form,
                tc.cadastral_parcel_address AS Location,
                ma.libel AS Activities,
                tp.telephone AS Telephone,
                tp.email AS Email,
                tp.unique_land_identifier_of_ivory_coast AS IDUFICI,
                tp.date_and_time_of_the_inspection AS Date
            FROM 
                `tabEnterprise` AS tp
            JOIN 
                `tabCadastral Parcel` AS tc 
                ON tp.cadastral_parent = tc.name
            LEFT JOIN 
                `tabEnterprise Main Activity` AS ma ON ma.name = tp.main_activity
            LEFT JOIN 
                `tabEnterprise Legal Form` AS lf ON lf.name = tp.legal_form
            WHERE 
                tp.date_and_time_of_the_inspection BETWEEN %s AND %s
        """

        conditions = []

        if is_admin:
            params = [start_date, end_date]
        else:
            query += " AND tp.cadastral_parent IN %s"
            params = [start_date, end_date, tuple(allowed_parents)]

        if region:
            conditions.append("tc.region = %s")
            params.append(region)
        if municipality:
            conditions.append("tc.municipality = %s")
            params.append(municipality)
        if "said_emails" in frappe.form_dict:
            said_emails = frappe.form_dict.get("said_emails")
            if isinstance(said_emails, str):
                said_emails = json.loads(said_emails)
            if said_emails:
                placeholders = ','.join(['%s'] * len(said_emails))
                conditions.append(f"tp.said_cheif_email IN ({placeholders})")
                params.extend(said_emails)
        if "said_names" in frappe.form_dict:
            said_names = frappe.form_dict.get("said_names")
            if isinstance(said_names, str):
                said_names = json.loads(said_names)
            if said_names:
                placeholders = ','.join(['%s'] * len(said_names))
                conditions.append(f"tc.said IN ({placeholders})")
                params.extend(said_names)             
        if based_on=='section_based_list' and based_list:
            based_list=json.loads(based_list) if isinstance(based_list,str) else based_list
            m=[i.split(':')[0] for i in based_list if ':' in i]
            s=[i.split(':')[1] for i in based_list if ':' in i]
            if m:conditions.append(f"tc.municipality IN ({','.join(['%s']*len(m))})");params.extend(m)
            if s:conditions.append(f"tc.section IN ({','.join(['%s']*len(s))})");params.extend(s)

        elif based_on=='parcel_based_list' and based_list:
            based_list=json.loads(based_list) if isinstance(based_list,str) else based_list
            m=[i.split(':')[0] for i in based_list if len(i.split(':'))>=3]
            s=[i.split(':')[1] for i in based_list if len(i.split(':'))>=3]
            p=[i.split(':')[2] for i in based_list if len(i.split(':'))>=3]
            if m:conditions.append(f"tc.municipality IN ({','.join(['%s']*len(m))})");params.extend(m)
            if s:conditions.append(f"tc.section IN ({','.join(['%s']*len(s))})");params.extend(s)
            if p:conditions.append(f"tc.cadastral_parcel_number IN ({','.join(['%s']*len(p))})");params.extend(p)

        if conditions:
            query += " AND " + " AND ".join(conditions)

        count_query = f"SELECT COUNT(*) as total FROM ({query}) as subquery"
        total = frappe.db.sql(count_query, params, as_dict=True)[0].total

        query += " ORDER BY tp.date_and_time_of_the_inspection DESC"
        query += f" LIMIT {records_per_page} OFFSET {offset}"

        data = frappe.db.sql(query, params, as_dict=True)

        enterprise_names = [row.get("enterprise_name") for row in data]

        comments_map = {}
        if enterprise_names:
            comments = frappe.db.sql("""
                SELECT reference_name, content
                FROM `tabComment`
                WHERE reference_name IN %s
                AND comment_type = 'Comment'
                ORDER BY creation DESC
            """, (tuple(enterprise_names),), as_dict=True)

            for comment in comments:
                if comment.reference_name not in comments_map:
                    comments_map[comment.reference_name] = comment.content

        for row in data:
            enterprise_name = row.get("enterprise_name")
            row["Reason_for_Rejection"] = comments_map.get(enterprise_name, "-")
            row["enterprise_name"] = row.get("enterprise_name")

        return {
            "data": data,
            "total": total
        }
    except Exception as e:
        frappe.log_error(f"Error fetching personal data: {str(e)}")
        return {"data": [], "total": 0}
    

@frappe.whitelist()
def export_personal_data_to_csv(start_date, end_date, user_email, region=None, municipality=None, based_on=None, based_list=None, said_emails=None, said_names=None):
    try:
        result = get_personal_data(
            start_date=start_date,
            end_date=end_date,
            page=1,
            records_per_page=1000000,  
            municipality=municipality,
            based_on=based_on,
            based_list=based_list,
            said_emails=said_emails,
            said_names=said_names
        )

        data = result.get("data", [])
        if not data:
            return {"csv_content": None}

        output = StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        headers = [
            _("Enterprise"), _("Region"), _("Commune"), _("SAID"), _("Name of SAID"),  _("Section"), _("Plot"), _("NCC"),
            _("Company Name or Surname and First Names"), _("Legal Status"),
            _("Location / Geographical Address"), _("Activities"), _("Contact"), _("E-Mail"),
            _("IDUFICI"), _("Date of Visit"), _("Reason for Rejection")
        ]
        writer.writerow(headers)

        for row in data:
            date_str = "-"
            if row.get("Date"):
                try:
                    date_obj = datetime.strptime(str(row["Date"]), "%Y-%m-%d %H:%M:%S")
                    date_str = date_obj.strftime("%d/%m/%Y")
                except ValueError:
                    pass

            writer.writerow([
                row.get("enterprise_name", "-"),
                row.get("Region", "-"),
                row.get("Commune", "-"),
                row.get("SAID", "-"),
                row.get("NameofSAID", "-"),
                row.get("Section", "-"),
                row.get("Plot", "-"),
                row.get("NCC", "-"),
                row.get("Company_name", "-"),
                row.get("Legal_Form", "-"),
                row.get("Location", "-"),
                row.get("Activities", "-"),
                row.get("Telephone", "-"),
                row.get("Email", "-"),
                row.get("IDUFICI", "-"),
                date_str,
                row.get("Reason_for_Rejection", "-")
            ])

        csv_content = output.getvalue()
        output.close()

        return {"csv_content": csv_content}

    except Exception as e:
        frappe.log_error(f"Error exporting personal data to CSV: {str(e)}")
        return {"csv_content": None}
    

@frappe.whitelist()
def get_all_said_emails():
    try:
        said_emails = frappe.db.sql("""
            SELECT DISTINCT said_cheif_email
            FROM `tabEnterprise`
            WHERE said_cheif_email IS NOT NULL
            AND said_cheif_email != ''
            ORDER BY said_cheif_email
        """, as_list=True)

        return [name[0] for name in said_emails]
    except Exception as e:
        frappe.log_error(f"Error fetching SAID mails: {str(e)}")
        return []


@frappe.whitelist()
def get_all_said_names(region=None, municipality=None, section=None, parcel=None):
    conditions = []
    
    if region:
        conditions.append(f"region = '{region}'")
    if municipality:
        municipality_list = frappe.parse_json(municipality)
        if municipality_list:
            municipality_clause = ', '.join([f"'{m}'" for m in municipality_list])
            conditions.append(f"municipality IN ({municipality_clause})")
    if section:
        section_list = frappe.parse_json(section)
        if section_list:
            section_clause = ', '.join([f"'{s.split(':')[1]}'" if ':' in s else f"'{s}'" for s in section_list])
            conditions.append(f"section IN ({section_clause})")
    if parcel:
        parcel_list = frappe.parse_json(parcel)
        if parcel_list:
            parcel_clause = ', '.join([f"'{p.split(':')[2]}'" if ':' in p else f"'{p}'" for p in parcel_list])
            conditions.append(f"cadastral_parcel_number IN ({parcel_clause})")

    where = " AND ".join(conditions)
    query = f"""
        SELECT DISTINCT said FROM `tabCadastral Parcel`
        WHERE said IS NOT NULL AND said != ''
        {f'AND {where}' if where else ''}
        ORDER BY said
    """
    return [row[0] for row in frappe.db.sql(query, as_list=True)]

