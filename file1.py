import os
import rasterio
from rasterio.crs import CRS

def initialize_lunar_workspace(input_raster_path):
    """
    Ingests a raw lunar dataset, validates its embedded metadata, 
    and instantiates the standard IAU2000 Lunar South Pole Stereographic CRS.
    """
    if not os.path.exists(input_raster_path):
        raise FileNotFoundError(f"Target data file not found at: {input_raster_path}")

    # Step 1: Define the target Proj4 string for the Lunar South Pole
    # This mathematically standardizes our grid metric units to meters
    lunar_south_pole_proj4 = (
        "+proj=stere +lat_0=-90 +lon_0=0 +k=1 +x_0=0 +y_0=0 "
        "+a=1737400 +b=1737400 +units=m +no_defs"
    )
    target_crs = CRS.from_string(lunar_south_pole_proj4)
    
    print("=" * 60)
    print("INITIALIZING MODULE 1: SPATIAL STANDARDIZATION")
    print("=" * 60)
    print(f"Target CRS Initialized: Moon South Pole Stereographic")
    print(f"Reference Sphere Radius: {target_crs.to_dict().get('a')} meters\n")

    # Step 2: Ingest the dataset and parse headers
    with rasterio.open(input_raster_path) as src:
        # Extract metadata dictionary
        meta = src.meta.copy()
        bounds = src.bounds
        
        print(f"--- Raw File Profile: {os.path.basename(input_raster_path)} ---")
        print(f"Dimensions (WxH):    {src.width} x {src.height} pixels")
        print(f"Bands Detected:      {src.count}")
        print(f"Data Storage Type:   {src.dtypes[0]}")
        print(f"Missing Data Flag:   {src.nodata}")
        print(f"Current Embedded CRS: {src.crs}")
        print("\n--- Affine Transform Matrix ---")
        print(f"| {src.transform.a:12.4f}  {src.transform.b:12.4f}  {src.transform.c:12.4f} |")
        print(f"| {src.transform.d:12.4f}  {src.transform.e:12.4f}  {src.transform.f:12.4f} |")
        print("-" * 60)
        print(f"Bounding Box Coordinates:")
        print(f"  Left (Min X/Lon):  {bounds.left}")
        print(f"  Bottom (Min Y/Lat): {bounds.bottom}")
        print(f"  Right (Max X/Lon): {bounds.right}")
        print(f"  Top (Max Y/Lat):    {bounds.top}")
        print("=" * 60)
        
        # Check if the file is already projected or needs warping
        if src.crs == target_crs:
            print("[STATUS] Input file matches target CRS. Proceed directly to cropping.")
            needs_reprojection = False
        else:
            print("[STATUS] Projection mismatch detected. Reprojection required.")
            needs_reprojection = True
            
        return meta, needs_reprojection, target_crs

# --- Execution Entry Point ---
if __name__ == "__main__":
    # Replace this placeholder string with the actual path to your provided DFSAR or OHRC file
    SAMPLE_FILE = "Site01_final_adj_5mpp_surf.tif"
    
    try:
        file_meta, reproject_flag, standardized_crs = initialize_lunar_workspace(SAMPLE_FILE)
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        print("\n--> To test the script framework without a live file, pass a valid path to any geospatial .tif file.")