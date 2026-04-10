import pandas as pd
import geopandas as gpd
import json

# --- CONFIGURATION ---
FILES = {
    'neighborhoods': 'City_of_Edmonton_-_Neighbourhoods_(Centroid_Point)_20260208.geojson',
    'lrt_stops': 'LRT_Stations_and_Stops_20260212.geojson',
    'bike_routes': 'Bike_Routes_20260212.geojson',
    'parks': 'Parks_20260208.geojson',
    'census': '2019_Census_-_Population_by_Age_Range_(Neighbourhood_Ward)_20260222.csv',
    'business': 'City_of_Edmonton_-_Business_Licences_20260222.csv',
    'schools': 'Edmonton_Public_Schools_(2019)_20260217.geojson',
    'attractions': 'Attractions_20260217.geojson'
}

# Urban Core Bounding Box [Min Lon, Min Lat, Max Lon, Max Lat]
# Focuses on University, Strathcona, Oliver, and Downtown
SUBSET_BBOX = [-113.545, 53.510, -113.475, 53.555]

def process_master_data():
    try:
        print("1. Loading and projecting datasets...")
        # Projecting to UTM Zone 12N (EPSG:32612) for accurate metric math
        gdf_hoods = gpd.read_file(FILES['neighborhoods']).to_crs(epsg=32612)
        gdf_lrt = gpd.read_file(FILES['lrt_stops']).to_crs(epsg=32612)
        gdf_parks = gpd.read_file(FILES['parks']).to_crs(epsg=32612)
        gdf_bikes = gpd.read_file(FILES['bike_routes']).to_crs(epsg=32612)
        gdf_schools = gpd.read_file(FILES['schools']).to_crs(epsg=32612)
        gdf_attr = gpd.read_file(FILES['attractions']).to_crs(epsg=32612)
        
        # Clean IDs and create Buffers (1.5km) to capture amenities
        gdf_hoods['number'] = gdf_hoods['number'].astype(str)
        gdf_hoods_poly = gdf_hoods.copy()
        gdf_hoods_poly['geometry'] = gdf_hoods_poly.geometry.buffer(1500)

        print("2. Integrating Census & Business data...")
        # Census processing
        df_census = pd.read_csv(FILES['census'])
        df_census['Population'] = df_census['Population'].astype(str).str.replace(',', '').astype(int)
        youth_stats = df_census[df_census['Age Range'].isin(['0-4', '5-9', '10-14', '15-19'])]
        youth_sum = youth_stats.groupby('Neighbourhood Number')['Population'].sum().reset_index(name='youth_pop')
        youth_sum['Neighbourhood Number'] = youth_sum['Neighbourhood Number'].astype(str)

        # Grocery processing
        df_biz = pd.read_csv(FILES['business'])
        grocery_kw = 'Market|Foods|Grocery|Supermarket|Sobeys|Safeway|No Frills|Save-On'
        df_grocery = df_biz[df_biz['Business Name'].str.contains(grocery_kw, case=False, na=False)].dropna(subset=['Latitude', 'Longitude'])
        gdf_grocery = gpd.GeoDataFrame(df_grocery, geometry=gpd.points_from_xy(df_grocery.Longitude, df_grocery.Latitude), crs="EPSG:4326").to_crs(epsg=32612)

        print("3. Calculating Scores...")
        # Proximity scores (0 to 1 scale)
        gdf_hoods['T_score'] = [max(0, 1 - (gdf_lrt.distance(pt).min() / 1500)) for pt in gdf_hoods.geometry]
        gdf_hoods['I_score'] = [max(0, 1 - (gdf_parks.distance(pt).min() / 1500)) for pt in gdf_hoods.geometry]
        gdf_hoods['P_score'] = [1.0 if gdf_bikes.distance(pt).min() < 500 else 0.0 for pt in gdf_hoods.geometry]

        # Amenity counts via Buffered Join
        def get_count(poly_gdf, points):
            return gpd.sjoin(points, poly_gdf, how="inner", predicate="within").groupby('index_right').size()

        gdf_hoods['s_count'] = get_count(gdf_hoods_poly, gdf_schools)
        gdf_hoods['g_count'] = get_count(gdf_hoods_poly, gdf_grocery)
        gdf_hoods = gdf_hoods.merge(youth_sum, left_on='number', right_on='Neighbourhood Number', how='left').fillna(0)

        # Final Master Belonging Score Logic
        def score_logic(row):
            base = (row['T_score'] * 0.2) + (row['P_score'] * 0.2) + (row['I_score'] * 0.2)
            destinations = (row['s_count'] * 0.3) + (row['g_count'] * 0.1)
            # Youth Multiplier
            if row['youth_pop'] > 500: destinations *= 1.2 
            return round(base + destinations, 3)

        gdf_hoods['belonging_score'] = gdf_hoods.apply(score_logic, axis=1)

        # --- EXPORT 1: FULL CITY ---
        gdf_full = gdf_hoods.to_crs(epsg=4326)
        full_features = []
        for _, row in gdf_full.iterrows():
            full_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [row.geometry.x, row.geometry.y]},
                "properties": {"neighborhood": row['name_mixed'], "score": row['belonging_score'], "amenities": f"S:{int(row['s_count'])} G:{int(row['g_count'])}"}
            })
        with open("PROJECT_HOMETOWNS_FULL.geojson", 'w') as f:
            json.dump({"type": "FeatureCollection", "features": full_features}, f)

        # --- EXPORT 2: URBAN CORE SUBSET ---
        mask = (gdf_full.geometry.x >= SUBSET_BBOX[0]) & (gdf_full.geometry.x <= SUBSET_BBOX[2]) & \
               (gdf_full.geometry.y >= SUBSET_BBOX[1]) & (gdf_full.geometry.y <= SUBSET_BBOX[3])
        gdf_subset = gdf_full[mask]
        
        subset_features = []
        for _, row in gdf_subset.iterrows():
            subset_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [row.geometry.x, row.geometry.y]},
                "properties": {"neighborhood": row['name_mixed'], "score": row['belonging_score'], "marker-color": "#ff4444" if row['belonging_score'] > 0.8 else "#333333"}
            })
        with open("PROJECT_HOMETOWNS_SUBSET.geojson", 'w') as f:
            json.dump({"type": "FeatureCollection", "features": subset_features}, f)

        print("\nSUCCESS: Generated 'PROJECT_HOMETOWNS_FULL.geojson' and 'PROJECT_HOMETOWNS_SUBSET.geojson'.")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    process_master_data()