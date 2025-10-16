import frappe
from frappe import _
import json
from datetime import datetime
from shapely.geometry import Polygon, shape, Point
from shapely.ops import transform
import math
import requests
import random
import sys


# Function to get random color
def get_random_color():
    colors = ['#8E44AD']
    return random.choice(colors)


# Function to calculate polygon area in square meters (approximate)
def calculate_polygon_area(points):
    """
    Calculate approximate area of polygon in square meters
    Uses Shapely to calculate area in degrees, then converts to approximate meters
    """
    if len(points) < 3:
        return 0
    
    # Create Shapely polygon (lng, lat format)
    coords = [(p['lng'], p['lat']) for p in points]
    polygon = Polygon(coords)
    
    # Area in square degrees
    area_degrees = polygon.area
    
    # Approximate conversion to square meters (at equator: 1 degree ≈ 111,000 meters)
    # This is an approximation; for precise calculations, use projected coordinates
    area_m2 = area_degrees * (111000 ** 2)
    
    return area_m2


# Function to determine minimum zoom level based on polygon area
def get_minimum_zoom_for_area(area_m2):
    """
    Determine the minimum zoom level at which a polygon should appear
    based on its area
    
    Area thresholds:
    - >= 5000 m²: Show from zoom 15 (large parcels)
    - >= 1000 m²: Show from zoom 16 (medium parcels)
    - >= 200 m²: Show from zoom 17 (small parcels)
    - < 200 m²: Show from zoom 18 (very small parcels, show all)
    """
    if area_m2 >= 5000:
        return 15
    elif area_m2 >= 1000:
        return 16
    elif area_m2 >= 200:
        return 17
    else:
        return 18  # Show all polygons from zoom 18


# Function to simplify polygon using Douglas-Peucker algorithm
def simplify_coordinates(coords, tolerance):
    """
    Simplify coordinates using Shapely's simplify method
    """
    if len(coords) < 3:
        return coords
    
    # Convert to Shapely polygon for simplification
    if isinstance(coords[0], dict):
        polygon = Polygon([(point['lng'], point['lat']) for point in coords])
    else:
        polygon = Polygon([(lng, lat) for lng, lat in coords])
    
    simplified = polygon.simplify(tolerance, preserve_topology=True)
    
    # Convert back to our format
    result = [{'lat': lat, 'lng': lng} for lng, lat in simplified.exterior.coords]
    return result


# Function to ensure polygon ring is closed
def to_closed_ring(points):
    """Ensure the polygon ring is closed (first point == last point)"""
    if len(points) == 0:
        return points
    
    first = points[0]
    last = points[-1]
    
    if first['lat'] != last['lat'] or first['lng'] != last['lng']:
        return points + [first]
    
    return points


# Function to transform feature into polygon data with area calculation
def transform_feature_to_polygon_data(feature, tolerance=0, color_probability=0.6, current_zoom=15):
    if feature.get('geometry', {}).get('type') != 'Polygon':
        return None
    
    coords = feature['geometry']['coordinates'][0]
    properties = feature.get('properties', {})
    
    # Extract label from properties
    num_parcel = properties.get('NUM_PARCEL') or properties.get('NUM_PARC')
    section = (properties.get('NOM_SECTIO') or 
               properties.get('NUMERO_SEC') or 
               properties.get('SECTIONS') or 
               properties.get('NUM_SECT') or 
               properties.get('SECTION') or 
               properties.get('NOM_SECT') or 
               'Unknown')
    
    label = f"{section}{' - ' + str(num_parcel) if num_parcel else ''}"
    
    # Convert coordinates to our format
    points = [{'lat': lat, 'lng': lng} for lng, lat in coords]
    
    # Calculate area BEFORE simplification
    area_m2 = calculate_polygon_area(points)
    
    # Determine minimum zoom level for this polygon
    min_zoom = get_minimum_zoom_for_area(area_m2)
    
    # Skip this polygon if current zoom is below its minimum zoom
    if current_zoom < min_zoom:
        print(f"Skipping polygon with area {area_m2} m². Requires zoom level {min_zoom} but current zoom is {current_zoom}.")
        return None
    
    # Simplify if tolerance > 0
    if tolerance > 0:
        points = simplify_coordinates(points, tolerance)
    
    # Ensure closed ring
    points = to_closed_ring(points)
    
    # Check minimum points after simplification
    if len(points) < 4:
        print(f"Skipping simplified polygon with less than 4 points ({len(points)})")
        return None
    
    # Final area check after simplification
    simplified_area = calculate_polygon_area(points)
    if simplified_area < 1:  # Less than 1 m² after simplification
        print(f"Skipping polygon with area too small after simplification: {simplified_area:.2f} m²")
        return None
    
    # Assign color based on probability
    color = get_random_color() 
    
    result = {
        'points': points,
        'label': label,
        'area': round(area_m2, 2)  # Store original area for reference
    }
    
    if color:
        result['color'] = color
    
    return result


# Function to calculate bounding box from features
def calculate_bbox(features):
    """Calculate bounding box from list of polygon features"""
    if not features:
        return [0, 0, 0, 0]
    
    all_lngs = []
    all_lats = []
    
    for feature in features:
        for point in feature['points']:
            all_lngs.append(point['lng'])
            all_lats.append(point['lat'])
    
    return [min(all_lngs), min(all_lats), max(all_lngs), max(all_lats)]


# Function to calculate centroid from features
def calculate_centroid(features):
    """Calculate centroid from list of polygon features"""
    if not features:
        return {'lat': 0, 'lng': 0}
    
    total_lat = 0
    total_lng = 0
    total_points = 0
    
    for feature in features:
        for point in feature['points']:
            total_lat += point['lat']
            total_lng += point['lng']
            total_points += 1
    
    if total_points == 0:
        return {'lat': 0, 'lng': 0}
    
    return {
        'lat': total_lat / total_points,
        'lng': total_lng / total_points
    }


# Function to upload tile with subdivision
def upload_tile_with_subdivision(collection, zoom_level, x, y, features):
    if not features or len(features) == 0:
        return
    
    # Calculate bounds and centroid
    bounds = calculate_bbox(features)
    centroid = calculate_centroid(features)
    
    # Prepare tile data
    data = {
        'polygons': features,
        'metadata': {
            'zoomLevel': zoom_level,
            'x': x,
            'y': y,
            'bounds': bounds
        },
        'centroid': centroid,
        'updatedAt': datetime.now().isoformat()
    }
    
    # Calculate JSON size
    json_str = json.dumps(data, indent=2)
    json_size = len(json_str.encode('utf-8'))
    
    # If size < 1MB, save directly
    if json_size < 1024 * 1024:
        save_tile_to_frappe(collection, zoom_level, x, y, features, bounds, centroid)
        print(f"✅ Saved tile: {collection}/{zoom_level}/{x}/{y} ({len(features)} features, {json_size/1024:.2f} KB)")
    
    # If size >= 1MB and zoom < 20, subdivide
    elif zoom_level < 20:
        print(f"⚠️  Tile {zoom_level}-{x}-{y} too large ({json_size/1024:.2f} KB), subdividing...")
        
        next_zoom = zoom_level + 1
        next_x = x * 2
        next_y = y * 2
        
        # Create 4 buckets for subdivision
        buckets = [[], [], [], []]
        
        for feature in features:
            # Calculate centroid of this polygon
            poly_points = feature['points']
            poly_lat = sum(p['lat'] for p in poly_points) / len(poly_points)
            poly_lng = sum(p['lng'] for p in poly_points) / len(poly_points)
            
            # Calculate which tile this polygon belongs to at next zoom level
            tile_x = int(((poly_lng + 180) / 360) * (2 ** next_zoom))
            tile_y = int(((1 - math.log(math.tan(poly_lat * math.pi / 180) + 
                          1 / math.cos(poly_lat * math.pi / 180)) / math.pi) / 2) * (2 ** next_zoom))
            
            # Determine bucket index (0-3)
            idx = (tile_x % 2) + 2 * (tile_y % 2)
            buckets[idx].append(feature)
        
        # Recursively process each bucket
        upload_tile_with_subdivision(collection, next_zoom, next_x,     next_y,     buckets[0])
        upload_tile_with_subdivision(collection, next_zoom, next_x + 1, next_y,     buckets[1])
        upload_tile_with_subdivision(collection, next_zoom, next_x,     next_y + 1, buckets[2])
        upload_tile_with_subdivision(collection, next_zoom, next_x + 1, next_y + 1, buckets[3])
    
    else:
        print(f"⚠️  Tile {zoom_level}-{x}-{y} too large at max zoom ({json_size/1024:.2f} KB), skipping.")


# Function to save tile to Frappe
def save_tile_to_frappe(collection, zoom_level, x, y, features, bounds, centroid):
    """Save tile data to Frappe DocType"""
    try:
        # Check if tile already exists
        existing = frappe.db.exists('Tile Data', {
            'region': collection,
            'zoom_level': zoom_level,
            'x_coord': x,
            'y_coord': y
        })
        
        if existing:
            # Update existing tile
            doc = frappe.get_doc('Tile Data', existing)
            doc.tile_data = json.dumps(features)
            doc.centroid = json.dumps({"lat": centroid["lat"], "lon": centroid["lng"]})
            doc.bounds = json.dumps({
                "left": bounds[0], 
                "bottom": bounds[1], 
                "right": bounds[2], 
                "top": bounds[3]
            })
            doc.updated_at = datetime.now()
            doc.save(ignore_permissions=True)
        else:
            # Create new tile
            tile_data_doc = frappe.get_doc({
                "doctype": "Tile Data",
                "region": collection,
                "zoom_level": zoom_level,
                "x_coord": x,
                "y_coord": y,
                "tile_data": json.dumps(features),
                "centroid": json.dumps({"lat": centroid["lat"], "lon": centroid["lng"]}),
                "bounds": json.dumps({
                    "left": bounds[0], 
                    "bottom": bounds[1], 
                    "right": bounds[2], 
                    "top": bounds[3]
                }),
                "updated_at": datetime.now()
            })
            tile_data_doc.insert(ignore_permissions=True)
        
        frappe.db.commit()
    
    except Exception as e:
        print(f"❌ Error saving tile {zoom_level}-{x}-{y}: {str(e)}")
        frappe.db.rollback()


# Function to generate tiled GeoJSON with area-based filtering
def generate_tiled_geojson(features, zoom_level, simplify_tolerance=0):
    tiles = {}
    skipped_by_area = 0
    
    for feature in features:
        if feature.get('geometry', {}).get('type') != 'Polygon':
            continue
        
        # Calculate centroid from coordinates
        coords = feature['geometry']['coordinates'][0]
        lngs = [lng for lng, lat in coords]
        lats = [lat for lng, lat in coords]
        lon = sum(lngs) / len(lngs)
        lat = sum(lats) / len(lats)
        
        # Calculate tile coordinates
        x = int(((lon + 180) / 360) * (2 ** zoom_level))
        y = int(((1 - math.log(math.tan(lat * math.pi / 180) + 
                1 / math.cos(lat * math.pi / 180)) / math.pi) / 2) * (2 ** zoom_level))
        
        key = f"{zoom_level}-{x}-{y}"
        
        # Transform feature with simplification and area filtering
        polygon_data = transform_feature_to_polygon_data(feature, simplify_tolerance, 0.6, zoom_level)
        if not polygon_data:
            skipped_by_area += 1
            continue
        
        if key not in tiles:
            tiles[key] = {
                'zoomLevel': zoom_level,
                'x': x,
                'y': y,
                'features': [],
                'centroid': {'lat': lat, 'lon': lon}
            }
        
        tiles[key]['features'].append(polygon_data)
    
    if skipped_by_area > 0:
        print(f"   ℹ️  Skipped {skipped_by_area} polygons (too small for zoom {zoom_level})")
    
    return tiles


# Function to fetch GeoJSON data from URL
def fetch_geojson_from_url(url):
    """Fetch GeoJSON data from a given URL"""
    try:
        response = requests.get(url, timeout=45)
        response.raise_for_status()
        
        geojson_data = response.json()
        
        if not isinstance(geojson_data, dict) or geojson_data.get("type") != "FeatureCollection":
            raise ValueError("Invalid GeoJSON: Expected a FeatureCollection")
        
        return geojson_data
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Error fetching GeoJSON from {url}: {e}")
        return {"type": "FeatureCollection", "features": []}
    except ValueError as ve:
        print(f"❌ Invalid GeoJSON format: {ve}")
        return {"type": "FeatureCollection", "features": []}


# Function to process each source
def process_source(url, collection):
    try:
        print(f"\n📍 Processing collection: {collection}")
        
        # Fetch GeoJSON data
        geojson = fetch_geojson_from_url(url)
        features = geojson.get('features', [])
        
        if not features:
            print(f"⚠️  No features found for {collection}")
            return
        
        print(f"   Total features to process: {len(features)}")
        
        min_zoom = 15
        max_zoom = 20
        
        # Process each zoom level
        for zoom in range(min_zoom, max_zoom + 1):
            tolerance = (20 - zoom) * 0.0001  # Simplify lower zooms more
            print(f"\n[{collection}] Processing zoom level {zoom} with tolerance {tolerance}")
            
            # Generate tiles with area-based filtering
            tiles = generate_tiled_geojson(features, zoom, tolerance)
            
            total_features_in_tiles = sum(len(tile['features']) for tile in tiles.values())
            print(f"   Generated {len(tiles)} tiles with {total_features_in_tiles} polygons")
            
            # Upload tiles with subdivision
            for tile_key, tile in tiles.items():
                upload_tile_with_subdivision(
                    collection, 
                    tile['zoomLevel'], 
                    tile['x'], 
                    tile['y'], 
                    tile['features']
                )
        
        print(f"\n✅ Completed processing {collection}")
    
    except Exception as err:
        print(f"❌ Error processing {collection}: {str(err)}")


@frappe.whitelist()
def main():
    sources = [
        {
            "url": 'https://geoserver.groupstrategy7.com/geoserver/marcory_02_06_25/wms?service=WMS&version=1.1.0&request=GetMap&layers=marcory_02_06_25%3AMobile_Lot_marcory_2_6_25&bbox=-3.9988931065645748%2C5.269779511148065%2C-3.9538879129675544%2C5.319415286624702&width=696&height=768&srs=EPSG%3A4326&styles=&format=geojson',
            "collection": "Abidjan"
        },
        {
            "url": 'https://geoserver.groupstrategy7.com/geoserver/dabou_02_06_25/wms?service=WMS&version=1.1.0&request=GetMap&layers=dabou_02_06_25%3AMobile_Lot_dabou_2_6_25&bbox=-4.391495321575626%2C5.308011601517835%2C-4.347255453871916%2C5.343094881232202&width=768&height=609&srs=EPSG%3A4326&styles=&format=geojson',
            "collection": "Lagunes"
        },
        {
            "url": 'https://geoserver.groupstrategy7.com/geoserver/aboisso_29_08_25/wms?service=WMS&version=1.1.0&request=GetMap&layers=aboisso_29_08_25%3AMobile%20LOTS%204&bbox=-3.234421304344891%2C5.443568974296954%2C-3.1764186341133462%2C5.4919986293932315&width=768&height=641&srs=EPSG%3A4326&styles=&format=geojson',
            "collection": "Comoé"
        },
        {
            "url": 'https://geoserver.groupstrategy7.com/geoserver/korhogo_07_07_25/wms?service=WMS&version=1.1.0&request=GetMap&layers=korhogo_07_07_25%3AMobile_LOTS_KORHOGO_7_7_25&bbox=-5.724672890710018%2C9.379845964981914%2C-5.541241619118506%2C9.543650566373758&width=768&height=685&srs=EPSG%3A4326&styles=&format=geojson',
            "collection": "Savanes"
        }
    ]
    
    print("🚀 Starting tile generation process...")
    print("\n📊 Area-based zoom level thresholds:")
    print("   Zoom 15: >= 5000 m² (large parcels)")
    print("   Zoom 16: >= 1000 m² (medium parcels)")
    print("   Zoom 17: >= 200 m² (small parcels)")
    print("   Zoom 18-20: All polygons\n")
    
    for source in sources:
        process_source(source['url'], source['collection'])
    
    print("\n✅ All regions processed successfully!")
    return {"status": "success", "message": "All regions processed"}


@frappe.whitelist()
def fetch_tiles_for_bbox(zoom_level, bbox):
    """
    Fetch tiles that intersect with the given bounding box at specified zoom level
    Args:
        zoom_level: Zoom level (15-20)
        bbox: Bounding box as JSON string [min_lng, min_lat, max_lng, max_lat]
    Returns:
        List of polygon features
    """
    try:
        if int(zoom_level)< 14:
            return
        elif int(zoom_level)> 20:
            zoom_level = '20'
        # Parse bbox
        bbox = json.loads(bbox) if isinstance(bbox, str) else bbox
        
        if not isinstance(bbox, list) or len(bbox) != 4:
            return []
        
        min_lng, min_lat, max_lng, max_lat = [float(x) for x in bbox]
        
        # Get all tiles for this zoom level
        tiles = frappe.get_all(
            'Tile Data',
            filters={'zoom_level': int(zoom_level)},
            fields=['name', 'tile_data', 'bounds_left','bounds_right','bounds_top','bounds_bottom', 'region']
        )
        
        if not tiles:
            print(f"No tiles found for zoom level {zoom_level}")
            return []
        
        # Filter tiles that intersect with the bbox
        intersecting_polygons = []
        
        for tile in tiles:
            try:
                # Parse bounds (it's stored as JSON string)
                # bounds_str = tile.get('bounds', '{}')
                # tile_bounds = json.loads(bounds_str) if isinstance(bounds_str, str) else bounds_str
                
                # Check if tile bounds intersect with requested bbox
                tile_min_lng = float(tile.get('bounds_left', 0))
                tile_max_lng = float(tile.get('bounds_right', 0))
                tile_min_lat = float(tile.get('bounds_bottom', 0))
                tile_max_lat = float(tile.get('bounds_top', 0))
                
                # Check for intersection
                if (tile_max_lng >= min_lng and tile_min_lng <= max_lng and
                    tile_max_lat >= min_lat and tile_min_lat <= max_lat):
                    
                    # Get tile_data - it might be string or already parsed
                    tile_data = tile.get('tile_data', '[]')
                    
                    # Parse if it's a string
                    if isinstance(tile_data, str):
                        tile_polygons = json.loads(tile_data)
                    else:
                        tile_polygons = tile_data
                    
                    # Add polygons to result
                    if isinstance(tile_polygons, list):
                        intersecting_polygons.extend(tile_polygons)
                    
            except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
                print(f"Error processing tile {tile.get('name')}: {str(e)}")
                continue
        
        print(f"✅ Found {len(intersecting_polygons)} polygons for zoom {zoom_level}")
        return intersecting_polygons
    
    except Exception as e:
        print(f"❌ Error in fetch_tiles_for_bbox: {str(e)}")
        frappe.log_error(f"Tile Fetch Error: {str(e)}", "fetch_tiles_for_bbox")
        return []