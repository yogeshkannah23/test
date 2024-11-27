import os
import frappe

from .connection import get_connect_to_sigici_db


def get_telephone(sigici_dict):
    telephone = sigici_dict.get('telephone')
    if telephone:
        return '+225-' + telephone
    else:
        return ''
    
def get_linked_data(sigici_dict, field_name):
    if field_name == 'main_activity_sigici':
        data = sigici_dict.get('activite_id') or ''
        doc_name = "Enterprise Main Activity"
    else:
        data = sigici_dict.get('contribuable_regime_id') or ''
        doc_name = "Enterprise Tax Regime"

    if not frappe.db.exists(doc_name, data):
        return ''
    else:
        return data

def get_sigic_data_based_sigic(ncc_tan):
    sigici_name = 't_contribuable'
    sigici_fetched_data = {}
    query = f"""SELECT  * FROM {sigici_name} where ncc = '{ncc_tan}' limit 1;"""
    data = get_connect_to_sigici_db(query)
    if len(data):
        sigici_dict = data[0]
        sigici_fetched_data['email_sigici'] = sigici_dict.get('email') or ''
        sigici_fetched_data['name_sigici'] = sigici_dict.get('nom') or ''
        sigici_fetched_data['first_name_sigici'] = sigici_dict.get('prenom') or ''
        sigici_fetched_data['main_activity_sigici'] = get_linked_data(sigici_dict, 'main_activity_sigici')
        sigici_fetched_data['tax_regime_sigici'] = get_linked_data(sigici_dict, 'tax_regime_sigici')
        sigici_fetched_data['telephone_sigici'] = get_telephone(sigici_dict)
        sigici_fetched_data['rccm_sigici']= sigici_dict.get('numero_rccm') or ''
        sigici_fetched_data['share_capital_sigici']= sigici_dict.get('capital_social') or ''
        sigici_fetched_data['start_of_activity_sigici'] = sigici_dict.get('date_debut_activite') or ''
        sigici_fetched_data['postal_address_sigici'] = sigici_dict.get('adresse') or ''


    return sigici_fetched_data

