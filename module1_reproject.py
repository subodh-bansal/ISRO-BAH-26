import os
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.crs import CRS

def reproject_lunar_dem(input_path, output_path):
    """
    Warp a raw lunar DEM into the standardized IAU2000 Moon South Pole Stereographic projection.
    """
    # 1. Define our strict flat metric target projection
    lunar_south_pole_proj4 = (
        "+proj=stere +lat_0=-90 +lon_0=0 +k=1 +x_0=0 +y_0=0 "
        "+a=1737400 +b=1737400 +units=m +no_defs"
    )
    dst_crs = CRS.from_string(lunar_south_pole_proj4)

    print(f"Opening source file: {input_path}")
    
    # 2. Open the mismatched source file
    with rasterio.open(input_path) as src:
        
        # 3. Calculate the dimensions and coordinate matrix for the new flat map
        print("Calculating new coordinate transform matrix...")
        transform, width, height = calculate_default_transform(
            src.crs, dst_crs, src.width, src.height, *src.bounds
        )

        # 4. Copy the original metadata and update it with our new metric parameters
        kwargs = src.meta.copy()
        kwargs.update({
            'crs': dst_crs,
            'transform': transform,
            'width': width,
            'height': height,
            'nodata': src.nodata # Keep the same "blank space" flag
        })

        print(f"Creating standardized output file: {output_path}")
        print(f"New Dimensions: {width} x {height} pixels")
        
        # 5. Open the empty destination file and write the warped pixels into it
        with rasterio.open(output_path, 'w', **kwargs) as dst:
            for i in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, i),
                    destination=rasterio.band(dst, i),
                    src_transform=src.transform,
                    src_crs=src.crs,
                    dst_transform=transform,
                    dst_crs=dst_crs,
                    # We use Bilinear resampling for DEMs to keep elevation gradients smooth
                    resampling=Resampling.bilinear 
                )
                
    print("\n[SUCCESS] Reprojection complete. Your DEM is now ready for cropping.")

# --- Execution ---
if __name__ == "__main__":
    # Put the name of the file you just downloaded here
    INPUT_DEM = "LM7_final_adj_5mpp_surf.tif" 
    OUTPUT_DEM = "F2_Standardized_DEM.tif"
    
    if os.path.exists(INPUT_DEM):
        reproject_lunar_dem(INPUT_DEM, OUTPUT_DEM)
    else:
        print(f"[ERROR] Cannot find input file: {INPUT_DEM}")