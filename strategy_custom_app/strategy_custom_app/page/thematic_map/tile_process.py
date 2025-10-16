import json
import logging
from datetime import datetime
from shapely.geometry import Polygon
import math
import requests
import random
import csv
import os
from pathlib import Path

# Configure logging
LOG_DIR = "logs"
OUTPUT_DIR = "output"
Path(LOG_DIR).mkdir(exist_ok=True)
Path(OUTPUT_DIR).mkdir(exist_ok=True)

# Setup logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'{LOG_DIR}/tile_generation_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def get_random_color():
    """Get random color for polygon"""
    colors = ['#8E44AD']
    return random.choice(colors)


def calculate_polygon_area(points):
    """
    Calculate approximate area of polygon in square meters
    Uses Shapely to calculate area in degrees, then converts to approximate meters
    """
    if len(points) < 3:
        return 0
    
    coords = [(p['lng'], p['lat']) for p in points]
    polygon = Polygon(coords)
    
    # Area in square degrees
    area_degrees = polygon.area
    
    # Approximate conversion to square meters (at equator: 1 degree ≈ 111,000 meters)
    area_m2 = area_degrees * (111000 ** 2)
    
    return area_m2


def get_minimum_zoom_for_area(area_m2):
    """
    Determine the minimum zoom level at which a polygon should appear
    based on its area
    
    Updated area thresholds:
    - >= 5000 m²: Show from zoom 14 (largest parcels)
    - >= 1500 m²: Show from zoom 15 (large parcels)
    - >= 500 m²: Show from zoom 16 (medium parcels)
    - < 500 m²: Show from zoom 17+ (all polygons)
    """
    if area_m2 >= 5000:
        return 14
    elif area_m2 >= 1500:
        return 15
    elif area_m2 >= 500:
        return 16
    else:
        return 17  # Show all polygons from zoom 17


def simplify_coordinates(coords, tolerance):
    """Simplify coordinates using Shapely's simplify method"""
    if len(coords) < 3:
        return coords
    
    if isinstance(coords[0], dict):
        polygon = Polygon([(point['lng'], point['lat']) for point in coords])
    else:
        polygon = Polygon([(lng, lat) for lng, lat in coords])
    
    simplified = polygon.simplify(tolerance, preserve_topology=True)
    
    result = [{'lat': lat, 'lng': lng} for lng, lat in simplified.exterior.coords]
    return result


def to_closed_ring(points):
    """Ensure the polygon ring is closed (first point == last point)"""
    if len(points) == 0:
        return points
    
    first = points[0]
    last = points[-1]
    
    if first['lat'] != last['lat'] or first['lng'] != last['lng']:
        return points + [first]
    
    return points


def transform_feature_to_polygon_data(feature, tolerance=0, color_probability=0.6, current_zoom=14):
    """Transform feature into polygon data with area calculation"""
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
        logger.debug(f"Skipping polygon with area {area_m2:.2f} m². Requires zoom level {min_zoom} but current zoom is {current_zoom}.")
        return None
    
    # Simplify if tolerance > 0
    if tolerance > 0:
        points = simplify_coordinates(points, tolerance)
    
    # Ensure closed ring
    points = to_closed_ring(points)
    
    # Check minimum points after simplification
    if len(points) < 4:
        logger.debug(f"Skipping simplified polygon with less than 4 points ({len(points)})")
        return None
    
    # Final area check after simplification
    simplified_area = calculate_polygon_area(points)
    if simplified_area < 1:  # Less than 1 m² after simplification
        logger.debug(f"Skipping polygon with area too small after simplification: {simplified_area:.2f} m²")
        return None
    
    # Assign color based on probability
    color = get_random_color() 
    
    result = {
        'points': points,
        'label': label,
        'area': round(area_m2, 2)
    }
    
    if color:
        result['color'] = color
    
    return result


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


def save_tile_to_csv(csv_writer, collection, zoom_level, x, y, features, bounds, centroid):
    """Save tile data to CSV file"""
    try:
        tile_data_json = json.dumps(features)
        
        row = {
            'region': collection,
            'zoom_level': zoom_level,
            'x_coord': x,
            'y_coord': y,
            'tile_data': tile_data_json,
            'centroid_lat': centroid['lat'],
            'centroid_lng': centroid['lng'],
            'bounds_left': bounds[0],
            'bounds_bottom': bounds[1],
            'bounds_right': bounds[2],
            'bounds_top': bounds[3],
            'updated_at': datetime.now().isoformat(),
            'feature_count': len(features)
        }
        
        csv_writer.writerow(row)
        logger.info(f"✅ Saved tile: {collection}/{zoom_level}/{x}/{y} ({len(features)} features)")
        
    except Exception as e:
        logger.error(f"❌ Error saving tile {zoom_level}-{x}-{y}: {str(e)}")


def upload_tile_with_subdivision(csv_writer, collection, zoom_level, x, y, features):
    """Upload tile with subdivision if necessary"""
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
        save_tile_to_csv(csv_writer, collection, zoom_level, x, y, features, bounds, centroid)
        logger.info(f"Tile size: {json_size/1024:.2f} KB")
    
    # If size >= 1MB and zoom < 20, subdivide
    elif zoom_level < 20:
        logger.warning(f"⚠️  Tile {zoom_level}-{x}-{y} too large ({json_size/1024:.2f} KB), subdividing...")
        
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
        upload_tile_with_subdivision(csv_writer, collection, next_zoom, next_x,     next_y,     buckets[0])
        upload_tile_with_subdivision(csv_writer, collection, next_zoom, next_x + 1, next_y,     buckets[1])
        upload_tile_with_subdivision(csv_writer, collection, next_zoom, next_x,     next_y + 1, buckets[2])
        upload_tile_with_subdivision(csv_writer, collection, next_zoom, next_x + 1, next_y + 1, buckets[3])
    
    else:
        logger.warning(f"⚠️  Tile {zoom_level}-{x}-{y} too large at max zoom ({json_size/1024:.2f} KB), skipping.")


def generate_tiled_geojson(features, zoom_level, simplify_tolerance=0):
    """Generate tiled GeoJSON with area-based filtering"""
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
        logger.info(f"   ℹ️  Skipped {skipped_by_area} polygons (too small for zoom {zoom_level})")
    
    return tiles


def fetch_geojson_from_url(url):
    """Fetch GeoJSON data from a given URL"""
    try:
        logger.info(f"Fetching GeoJSON from URL...")
        response = requests.get(url, timeout=45)
        response.raise_for_status()
        
        geojson_data = response.json()
        
        if not isinstance(geojson_data, dict) or geojson_data.get("type") != "FeatureCollection":
            raise ValueError("Invalid GeoJSON: Expected a FeatureCollection")
        
        logger.info(f"Successfully fetched GeoJSON data")
        return geojson_data
    
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Error fetching GeoJSON from {url}: {e}")
        return {"type": "FeatureCollection", "features": []}
    except ValueError as ve:
        logger.error(f"❌ Invalid GeoJSON format: {ve}")
        return {"type": "FeatureCollection", "features": []}


def process_source(csv_writer, url, collection):
    """Process each source"""
    try:
        logger.info(f"\n📍 Processing collection: {collection}")
        
        # Fetch GeoJSON data
        geojson = fetch_geojson_from_url(url)
        features = geojson.get('features', [])
        
        if not features:
            logger.warning(f"⚠️  No features found for {collection}")
            return
        
        logger.info(f"   Total features to process: {len(features)}")
        
        min_zoom = 14
        max_zoom = 20
        
        # Process each zoom level
        for zoom in range(min_zoom, max_zoom + 1):
            tolerance = (20 - zoom) * 0.000001  # Simplify lower zooms more
            logger.info(f"\n[{collection}] Processing zoom level {zoom} with tolerance {tolerance}")
            
            # Generate tiles with area-based filtering
            tiles = generate_tiled_geojson(features, zoom, tolerance)
            
            total_features_in_tiles = sum(len(tile['features']) for tile in tiles.values())
            logger.info(f"   Generated {len(tiles)} tiles with {total_features_in_tiles} polygons")
            
            # Upload tiles with subdivision
            for tile_key, tile in tiles.items():
                upload_tile_with_subdivision(
                    csv_writer,
                    collection, 
                    tile['zoomLevel'], 
                    tile['x'], 
                    tile['y'], 
                    tile['features']
                )
        
        logger.info(f"\n✅ Completed processing {collection}")
    
    except Exception as err:
        logger.error(f"❌ Error processing {collection}: {str(err)}", exc_info=True)


def main():
    """Main function to run the tile generation process"""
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
    
    logger.info("🚀 Starting tile generation process...")
    logger.info("\n📊 Area-based zoom level thresholds:")
    logger.info("   Zoom 14: >= 5000 m² (largest parcels)")
    logger.info("   Zoom 15: >= 1500 m² (large parcels)")
    logger.info("   Zoom 16: >= 500 m² (medium parcels)")
    logger.info("   Zoom 17-20: All polygons\n")
    
    # Create CSV file
    output_file = f"{OUTPUT_DIR}/tile_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    fieldnames = [
        'region', 'zoom_level', 'x_coord', 'y_coord', 
        'tile_data', 'centroid_lat', 'centroid_lng',
        'bounds_left', 'bounds_bottom', 'bounds_right', 'bounds_top',
        'updated_at', 'feature_count'
    ]
    
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for source in sources:
            process_source(writer, source['url'], source['collection'])
    
    logger.info(f"\n✅ All regions processed successfully!")
    logger.info(f"📄 Output saved to: {output_file}")
    return {"status": "success", "message": "All regions processed", "output_file": output_file}


if __name__ == "__main__":
    main()