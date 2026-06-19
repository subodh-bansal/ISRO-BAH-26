import os
import rasterio
import numpy as np

def generate_psr_mask(dem_path, output_mask_path):
    """
    Simulates polar solar illumination across multiple azimuths to generate 
    a binary mask of Permanently Shadowed Regions (PSRs).
    """
    print(f"Loading DEM matrix: {dem_path}")
    
    with rasterio.open(dem_path) as src:
        dem = src.read(1).astype('float32')
        meta = src.meta.copy()
        
        # Extract pixel size in meters to calculate slope accurately
        dx = src.transform.a
        dy = -src.transform.e  # e is usually negative in affine transforms
        
        # Replace completely empty void data with NaNs for the calculation
        nodata_mask = (dem == src.nodata)
        dem[nodata_mask] = np.nan
        
        print("Calculating terrain normal vectors (Slope and Aspect)...")
        # Calculate the gradient (dz/dx and dz/dy)
        dz_dx, dz_dy = np.gradient(dem, dx, dy)
        
        # Slope represents the steepness of the terrain
        slope = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
        
        # Aspect represents the compass direction the terrain is facing
        aspect = np.arctan2(dz_dy, -dz_dx)
        
    # --- Solar Simulation Variables ---
    sun_elevation = np.radians(1.54) # Max sun height at the lunar pole
    # Test 8 compass directions to simulate a full lunar day rotation
    azimuths = np.radians([0, 45, 90, 135, 180, 225, 270, 315]) 
    
    # Initialize a master shadow array. Start by assuming everything is a shadow (True)
    master_psr_mask = np.ones(dem.shape, dtype=bool)
    
    print(f"Simulating solar illumination at {np.degrees(sun_elevation):.2f} degrees elevation...")
    
    for az in azimuths:
        # Calculate the local incidence angle (Lambertian Reflectance Model)
        # Formula: cos(i) = cos(slope)*sin(sun_elev) + sin(slope)*cos(sun_elev)*cos(sun_azimuth - aspect)
        illumination = (np.cos(slope) * np.sin(sun_elevation)) + \
                       (np.sin(slope) * np.cos(sun_elevation) * np.cos(az - aspect))
                       
        # If illumination is > 0, sunlight hits the pixel.
        # We update the master mask: if it gets light even once, it is NOT a PSR.
        sunlight_hits = illumination > 0
        master_psr_mask[sunlight_hits] = False

    # Clean up the edges and nodata areas (they aren't PSRs, they are just blank space)
    master_psr_mask[nodata_mask] = False

    # Convert the boolean mask (True/False) to a binary integer mask (1/0)
    final_mask = master_psr_mask.astype('uint8')
    psr_pixel_count = np.sum(final_mask)
    
    print(f"\n[ANALYSIS COMPLETE]")
    print(f"Total PSR pixels detected: {psr_pixel_count}")
    print(f"Estimated PSR Area: {(psr_pixel_count * dx * dy) / 1_000_000:.2f} sq km")

    # Save the binary mask to a new TIFF file
    meta.update({
        'dtype': 'uint8',
        'nodata': 0,
        'count': 1
    })

    with rasterio.open(output_mask_path, 'w', **meta) as dst:
        dst.write(final_mask, 1)
        
    print(f"Saved binary PSR mask to: {output_mask_path}")

# --- Execution ---
if __name__ == "__main__":
    INPUT_DEM = "F2_Standardized_DEM.tif" # From Step 1.2
    OUTPUT_MASK = "F2_PSR_Mask.tif"
    
    if os.path.exists(INPUT_DEM):
        generate_psr_mask(INPUT_DEM, OUTPUT_MASK)
    else:
        print(f"[ERROR] Cannot find input DEM: {INPUT_DEM}")