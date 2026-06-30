import os
import rasterio
import numpy as np

def generate_raytraced_psr_macro(dem_path, output_mask_path):
    print(f"Loading Macro DEM matrix: {dem_path}")
    
    with rasterio.open(dem_path) as src:
        dem = src.read(1).astype('float32')
        meta = src.meta.copy()
        
        # 1. FORCE POSITIVE RESOLUTION
        res = abs(src.transform.a)  
        
        # 2. ROBUST NODATA CATCHER
        # Planetary DEMs often use absolute radius (e.g., 1,737,400 meters) instead of relative elevation!
        # The previous filter (dem >= 20000) was accidentally deleting the entire Moon because the radius is 1.7 million.
        nodata_val = src.nodata if src.nodata is not None else -32768
        # Only target explicitly known NoData void values
        nodata_mask = (dem == nodata_val) | (dem <= -32000) | np.isnan(dem)
        
        # Print diagnostic so we know how much of the map is valid
        total_pixels = dem.size
        void_pixels = np.sum(nodata_mask)
        print(f"Total Pixels: {total_pixels:,} | Void Pixels: {void_pixels:,}")
        
        dem[nodata_mask] = -99999.0 # Drop voids into a bottomless pit
        
        # 3. UNIT DIAGNOSTICS
        valid_z = dem[~nodata_mask]
        
        # Failsafe if the entire map was flagged as void
        if len(valid_z) == 0:
            print("[CRITICAL ERROR] All pixels were flagged as NoData. Check the raster format.")
            return
            
        z_max = np.max(valid_z)
        z_min = np.min(valid_z)
        
        print(f"\n--- MATRIX DIAGNOSTICS ---")
        print(f"Resolution (X/Y): {res} units/pixel")
        print(f"Z-Elevation Range: {z_min:.2f} to {z_max:.2f}")
        
        # Auto-correct if the map is in kilometers
        if z_max < 20.0 and z_max > -20.0:
            print("WARNING: Elevations appear to be in Kilometers. Normalizing drop rate...")
            res = res / 1000.0  
            
    sun_elevation = 1.54 
    dz = res * np.tan(np.radians(sun_elevation)) 
    print(f"Ray Drop Rate (dz): {dz:.4f} Z-units per pixel\n")
    
    master_psr_mask = np.ones(dem.shape, dtype=bool)
    rows, cols = dem.shape
    
    print(f"Simulating Macro Ray-Traced Cast Shadows...")

    # --- 1. North to South ---
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[0, :].copy() 
    for i in range(1, rows):
        ray_height -= dz 
        shadow[i, :] = dem[i, :] < ray_height 
        ray_height = np.maximum(ray_height, dem[i, :]) 
    master_psr_mask &= shadow 
    print(f"Sweep 1 (N->S) - Pixels in shadow: {np.sum(master_psr_mask):,}")

    # --- 2. South to North ---
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[-1, :].copy() 
    for i in range(rows - 2, -1, -1):
        ray_height -= dz
        shadow[i, :] = dem[i, :] < ray_height
        ray_height = np.maximum(ray_height, dem[i, :])
    master_psr_mask &= shadow
    print(f"Sweep 2 (S->N) - Pixels in shadow: {np.sum(master_psr_mask):,}")

    # --- 3. West to East ---
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[:, 0].copy()
    for j in range(1, cols):
        ray_height -= dz
        shadow[:, j] = dem[:, j] < ray_height
        ray_height = np.maximum(ray_height, dem[:, j])
    master_psr_mask &= shadow
    print(f"Sweep 3 (W->E) - Pixels in shadow: {np.sum(master_psr_mask):,}")

    # --- 4. East to West ---
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[:, -1].copy()
    for j in range(cols - 2, -1, -1):
        ray_height -= dz
        shadow[:, j] = dem[:, j] < ray_height
        ray_height = np.maximum(ray_height, dem[:, j])
    master_psr_mask &= shadow
    print(f"Sweep 4 (E->W) - Pixels in shadow: {np.sum(master_psr_mask):,}")

    # --- Final Cleanup ---
    master_psr_mask[nodata_mask] = False 
    final_mask = master_psr_mask.astype('uint8')
    psr_pixel_count = np.sum(final_mask)
    
    print(f"\n[RAY-TRACING COMPLETE]")
    print(f"Total true PSR pixels detected: {psr_pixel_count:,}")

    # Save output
    meta.update({'dtype': 'uint8', 'nodata': 0, 'count': 1})
    with rasterio.open(output_mask_path, 'w', **meta) as dst:
        dst.write(final_mask, 1)
        
    print(f"Saved true binary PSR mask to: {output_mask_path}")

if __name__ == "__main__":
    INPUT_DEM = "LDEM_80S_80MPP_ADJ.tiff" # Exact name of your downloaded file
    OUTPUT_MASK = "Macro_South_Pole_PSR_Mask.tiff"
    
    if os.path.exists(INPUT_DEM):
        generate_raytraced_psr_macro(INPUT_DEM, OUTPUT_MASK)
    else:
        print(f"[ERROR] Cannot find {INPUT_DEM}")