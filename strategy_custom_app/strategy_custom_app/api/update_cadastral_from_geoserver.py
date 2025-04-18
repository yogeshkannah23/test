import frappe
import os
import pandas as pd

from pyproj import Transformer
from shapely.geometry import Point, Polygon

from .geoserver import get_data_from_api
from .url import get_geodata_formated
from strategy_custom_app.strategy_custom_app.api.constant import get_address


GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")


def sync_cadastral_data_from_geoserver(args):
    layer_name = args['layer_name']
    municipality = args['municipality']
    url = get_api_data_from_municipality(layer_name)
    if url:
        response = get_data_from_api(url)
        section_name, lots_name, ilots_name, geom, num_parcel, code, srs = get_municipality(municipality)
        if section_name:
            total_cadas_parcel = frappe.db.get_all('Cadastral Parcel', fields=['name', 'cadastral_parcel'],
                                                   filters=[["municipality", "=", municipality]])
            cps = [dict(i) for i in total_cadas_parcel]
            cps_df = pd.DataFrame(cps)
            total_cadas_parcel_count = len(total_cadas_parcel)
            batch_size = 50

            i=-1
            for i in range(0, total_cadas_parcel_count, batch_size):
                frappe.db.begin()
                try:
                    batch_data = cps_df.iloc[i:batch_size]
                    cadastral_parcel_series=batch_data["cadastral_parcel"].apply(
                        lambda x: x.split(" ")[1] if isinstance(x, str) and len(x.split(" ")) > 1 else None
                    )
                    batch_data['cadastral_parcel'] = cadastral_parcel_series
                    for index, data in batch_data.iterrows():
                        if data['cadastral_parcel']:
                            updated_layer_data = response[response[code]==data['cadastral_parcel']]
                            if not updated_layer_data.empty:

                                coordinates = get_avreage_latitude(updated_layer_data, geom ,num_parcel, code, srs)
                                if coordinates:
                                    longitude,latitude = coordinates[0],coordinates[1]
                                doc = frappe.get_doc("Cadastral Parcel", data['name'])

                                doc.section = updated_layer_data[section_name].iloc[0] if not updated_layer_data[section_name].isna().iloc[0] else ''
                                doc.lots = updated_layer_data[lots_name].iloc[0] if not updated_layer_data[lots_name].isna().iloc[0] else  ''
                                doc.ilots = updated_layer_data[ilots_name].iloc[0] if not updated_layer_data[ilots_name].isna().iloc[0] else ''
                                doc.cadastral_parcel = updated_layer_data[code].iloc[0] if not updated_layer_data[code].isna().iloc[0] else ''
                                num_parcel_par = updated_layer_data[num_parcel].iloc[0] if not updated_layer_data[num_parcel].isna().iloc[0] else ''
                                code_par = updated_layer_data[code].iloc[0] if not updated_layer_data[code].isna().iloc[0] else ''

                                doc.cadastral_parcel_number = num_parcel_par.astype(str)+" "+code_par
                                doc.longitude = longitude
                                doc.latitude = latitude
                                doc.cadastral_parcel_address = get_address(latitude, longitude)[0]

                                doc.db_update()
                                frappe.db.commit() 
                except Exception as e:
                    frappe.db.rollback()
                    frappe.log("Exception occurred while updating the cadastral parcel")

                



def get_api_data_from_municipality(layer_name):
    if layer_name:
        workspace = layer_name.split(':')[0]
        url = get_geodata_formated(layer_name, 'csv', workspace)
        return url
    

def get_municipality(municipality):
    return frappe.db.get_value('Municipality', municipality, ['section', 'lots', 'ilots', 'geom', 'num_parcel', 'code', 'srs'])


def get_avreage_latitude(data, geom_name, num_parcel, code, srs):
    coordinates_str = data.get(geom_name).iloc[0]
    try:
        if coordinates_str:
            coordinates_str = coordinates_str.replace('MULTIPOLYGON ', '').strip('()')
            coordinates_list = coordinates_str.split(', ')
            coordinates = [get_coordinates_from_str(coord) for coord in coordinates_list]

            polygon = Polygon(coordinates)
            centroid_x, centroid_y = polygon.centroid.x, polygon.centroid.y

            transformer = Transformer.from_crs(srs, 'EPSG:4326', always_xy=True)
            centroid_lon, centroid_lat = transformer.transform(centroid_x, centroid_y)

            centroid = [centroid_lon, centroid_lat]
            return centroid
    except Exception as e:
        return None
    
def get_coordinates_from_str(coord):
    try:
        coords_split = coord.split(' ')
        coords_float =[float(coord) if coord else 0.0 for coord in coords_split]
        return coords_float
    except Exception as e:
        print("Error occured while cooridinate")
