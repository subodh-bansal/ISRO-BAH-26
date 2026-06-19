import os
import rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer

def crop_target_roi(input_dem_path, output_crop_path):
    """
    Locates the geographic coordinates of Faustini F2, translates them to metric 
    stereographic coordinates, and clips out a tight 10km x 10km matrix workspace.
    """
    # 1. Target crater centers in raw degrees
    target_lat = -87.39
    target_lon = 82.31
    
    # 2. Define the source and destination coordinate systems for translation
    # Standard lunar geographic lat/lon degrees
    src_crs_geo = "+proj=longlat +a=1737400 +b=1737400 +no_defs" # Standard global lat/lon degrees
    dst_crs_proj = (
        "+proj=stere +lat_0=-90 +lon_0=0 +k=1 +x_0=0 +y_0=0 "
        "+a=1737400 +b=1737400 +units=m +no_defs"
    )
    
    # Initialize the coordinate transformer
    print("Translating spherical degrees to metric polar coordinates...")
    transformer = Transformer.from_crs(src_crs_geo, dst_crs_proj, always_xy=True)
    center_x, center_y = transformer.transform(target_lon, target_lat)
    
    print(f"Computed Center X (Meters): {center_x:.2f}")
    print(f"Computed Center Y (Meters): {center_y:.2f}")
    
    # 3. Establish the 10km x 10km bounding box (5000m buffer in all directions)
    half_window_size = 5000.0 
    min_x = center_x - half_window_size
    max_x = center_x + half_window_size
    min_y = center_y - half_window_size
    max_y = center_y + half_window_size
    
    # 4. Open our standardized DEM and execute a windowed read
    with rasterio.open(input_dem_path) as src:
        print(f"\nOpening source file for windowed extraction: {input_dem_path}")
        
        # Calculate the exact pixel row/col boundaries matching our metric coordinates
        crop_window = from_bounds(min_x, min_y, max_x, max_y, transform=src.transform)
        
        # Extract the underlying elevation data array only for that specific window
        cropped_array = src.read(1, window=crop_window)
        
        # Compute the updated spatial transform matrix specifically for this cropped tile
        cropped_transform = rasterio.windows.transform(crop_window, src.transform)
        
        # 5. Build and save the new cropped GeoTIFF profile
        kwargs = src.meta.copy()
        kwargs.update({
            'height': cropped_array.shape[0],
            'width': cropped_array.shape[1],
            'transform': cropped_transform
        })
        
        print(f"Writing focused crop matrix: {output_crop_path}")
        print(f"Workspace Resolution: {cropped_array.shape[1]} x {cropped_array.shape[0]} pixels")
        
        with rasterio.open(output_crop_path, 'w', **kwargs) as dst:
            dst.write(cropped_array, 1)
            
    print("\n[SUCCESS] Module 1.3 Complete. Focused 10km workspace generated.")

# --- Execution ---
if __name__ == "__main__":
    INPUT_FILE = "F2_Standardized_DEM.tif" # The file generated from Step 1.2
    OUTPUT_FILE = "F2_Study_Area_10km.tif"
    
    if os.path.exists(INPUT_FILE):
        crop_target_roi(INPUT_FILE, OUTPUT_FILE)
    else:
        print(f"[ERROR] Cannot find the standardized input file: {INPUT_FILE}")