import os
import rasterio
import numpy as np

def generate_raytraced_psr(dem_path, output_mask_path):
    print(f"Loading DEM matrix: {dem_path}")
    
    with rasterio.open(dem_path) as src:
        dem = src.read(1).astype('float32')
        meta = src.meta.copy()
        res = src.transform.a  # Spatial resolution (5 meters)
        
        # Mask out the void space around the edges
        nodata_mask = (dem == src.nodata)
        # Drop nodata values into a massive pit so they don't cast fake shadows
        dem[nodata_mask] = -99999.0 
        
    sun_elevation = 1.54 # Maximum lunar pole sun angle
    # How much the light ray drops in height (Z) for every pixel (X/Y) it travels
    dz = res * np.tan(np.radians(sun_elevation)) 
    
    # Start by assuming the whole map is in permanent shadow
    master_psr_mask = np.ones(dem.shape, dtype=bool)
    rows, cols = dem.shape
    
    print(f"Simulating Ray-Traced Cast Shadows at {sun_elevation} degrees...")

    # --- 1. Sun sweeping from the North (Azimuth 0) ---
    print("Sweeping sunlight from North to South...")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[0, :].copy() # Light hits the top edge of the map
    
    for i in range(1, rows):
        ray_height -= dz # Light ray angles downward
        shadow[i, :] = dem[i, :] < ray_height # If terrain is below the ray, it's shadowed
        ray_height = np.maximum(ray_height, dem[i, :]) # If terrain blocks ray, reset ray to peak height
        
    master_psr_mask &= shadow # Update master mask

    # --- 2. Sun sweeping from the South (Azimuth 180) ---
    print("Sweeping sunlight from South to North...")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[-1, :].copy() 
    
    for i in range(rows - 2, -1, -1):
        ray_height -= dz
        shadow[i, :] = dem[i, :] < ray_height
        ray_height = np.maximum(ray_height, dem[i, :])
        
    master_psr_mask &= shadow

    # --- 3. Sun sweeping from the West (Azimuth 270) ---
    print("Sweeping sunlight from West to East...")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[:, 0].copy()
    
    for j in range(1, cols):
        ray_height -= dz
        shadow[:, j] = dem[:, j] < ray_height
        ray_height = np.maximum(ray_height, dem[:, j])
        
    master_psr_mask &= shadow

    # --- 4. Sun sweeping from the East (Azimuth 90) ---
    print("Sweeping sunlight from East to West...")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[:, -1].copy()
    
    for j in range(cols - 2, -1, -1):
        ray_height -= dz
        shadow[:, j] = dem[:, j] < ray_height
        ray_height = np.maximum(ray_height, dem[:, j])
        
    master_psr_mask &= shadow

    # --- Final Cleanup ---
    master_psr_mask[nodata_mask] = False # Blank space is not a PSR
    final_mask = master_psr_mask.astype('uint8')
    psr_pixel_count = np.sum(final_mask)
    
    print(f"\n[RAY-TRACING COMPLETE]")
    print(f"Total true PSR pixels detected: {psr_pixel_count}")
    print(f"Estimated PSR Area: {(psr_pixel_count * res * res) / 1_000_000:.2f} sq km")

    # Save output
    meta.update({'dtype': 'uint8', 'nodata': 0, 'count': 1})
    with rasterio.open(output_mask_path, 'w', **meta) as dst:
        dst.write(final_mask, 1)
        
    print(f"Saved true binary PSR mask to: {output_mask_path}")

# --- Execution ---
if __name__ == "__main__":
    INPUT_DEM = "LM7_final_adj_5mpp_surf.tif" 
    OUTPUT_MASK = "Macro_Soth_Pole_PSR_Mask.tiff"
    
    if os.path.exists(INPUT_DEM):
        generate_raytraced_psr(INPUT_DEM, OUTPUT_MASK)
    else:
        print(f"[ERROR] Cannot find {INPUT_DEM}")