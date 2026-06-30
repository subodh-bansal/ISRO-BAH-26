import os
import rasterio
import numpy as np

def generate_micro_psr(dem_path, output_mask_path):
    print(f"Loading Micro-DEM: {dem_path}")
    
    with rasterio.open(dem_path) as src:
        dem = src.read(1).astype('float32')
        meta = src.meta.copy()
        res = abs(src.transform.a)  
        
        # Micro-tiles usually use standard nodata values or are perfectly clean
        nodata_val = src.nodata if src.nodata is not None else -32768
        nodata_mask = (dem == nodata_val) | np.isnan(dem)
        dem[nodata_mask] = -99999.0 
        
    sun_elevation = 12
    # Drop rate for straight sweeps (N, S, E, W)
    dz_straight = res * np.tan(np.radians(sun_elevation)) 
    # Drop rate for diagonal sweeps (Distance is res * sqrt(2))
    dz_diag = (res * np.sqrt(2)) * np.tan(np.radians(sun_elevation)) 
    
    master_psr_mask = np.ones(dem.shape, dtype=bool)
    rows, cols = dem.shape
    
    print(f"Simulating 8-Azimuth Solar Sweeps at {sun_elevation}° elevation...")

    # --- 1-4: The Straight Sweeps ---
    
    print("Sweep 1/8: North -> South")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[0, :].copy()
    for i in range(1, rows):
        ray_height -= dz_straight
        shadow[i, :] = dem[i, :] < ray_height
        ray_height = np.maximum(ray_height, dem[i, :])
    master_psr_mask &= shadow

    print("Sweep 2/8: South -> North")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[-1, :].copy()
    for i in range(rows - 2, -1, -1):
        ray_height -= dz_straight
        shadow[i, :] = dem[i, :] < ray_height
        ray_height = np.maximum(ray_height, dem[i, :])
    master_psr_mask &= shadow

    print("Sweep 3/8: West -> East")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[:, 0].copy()
    for j in range(1, cols):
        ray_height -= dz_straight
        shadow[:, j] = dem[:, j] < ray_height
        ray_height = np.maximum(ray_height, dem[:, j])
    master_psr_mask &= shadow

    print("Sweep 4/8: East -> West")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem[:, -1].copy()
    for j in range(cols - 2, -1, -1):
        ray_height -= dz_straight
        shadow[:, j] = dem[:, j] < ray_height
        ray_height = np.maximum(ray_height, dem[:, j])
    master_psr_mask &= shadow

    # --- 5-8: The Diagonal Sweeps ---
    
    print("Sweep 5/8: North-West -> South-East")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem.copy()
    for i in range(1, rows):
        for j in range(1, cols):
            ray_height[i, j] = max(dem[i, j], ray_height[i-1, j-1] - dz_diag)
            shadow[i, j] = dem[i, j] < (ray_height[i-1, j-1] - dz_diag)
    master_psr_mask &= shadow

    print("Sweep 6/8: South-East -> North-West")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem.copy()
    for i in range(rows - 2, -1, -1):
        for j in range(cols - 2, -1, -1):
            ray_height[i, j] = max(dem[i, j], ray_height[i+1, j+1] - dz_diag)
            shadow[i, j] = dem[i, j] < (ray_height[i+1, j+1] - dz_diag)
    master_psr_mask &= shadow

    print("Sweep 7/8: North-East -> South-West")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem.copy()
    for i in range(1, rows):
        for j in range(cols - 2, -1, -1):
            ray_height[i, j] = max(dem[i, j], ray_height[i-1, j+1] - dz_diag)
            shadow[i, j] = dem[i, j] < (ray_height[i-1, j+1] - dz_diag)
    master_psr_mask &= shadow

    print("Sweep 8/8: South-West -> North-East")
    shadow = np.zeros_like(dem, dtype=bool)
    ray_height = dem.copy()
    for i in range(rows - 2, -1, -1):
        for j in range(1, cols):
            ray_height[i, j] = max(dem[i, j], ray_height[i+1, j-1] - dz_diag)
            shadow[i, j] = dem[i, j] < (ray_height[i+1, j-1] - dz_diag)
    master_psr_mask &= shadow

    # --- Final Cleanup ---
    master_psr_mask[nodata_mask] = False 
    final_mask = master_psr_mask.astype('uint8')
    psr_pixel_count = np.sum(final_mask)
    
    print(f"\n[MICRO RAY-TRACING COMPLETE]")
    print(f"Total pure PSR pixels detected: {psr_pixel_count:,}")

    # Save output
    meta.update({'dtype': 'uint8', 'nodata': 0, 'count': 1})
    with rasterio.open(output_mask_path, 'w', **meta) as dst:
        dst.write(final_mask, 1)
        
    print(f"Saved highly accurate PSR mask to: {output_mask_path}")

if __name__ == "__main__":
    INPUT_DEM = "LM7_final_adj_5mpp_surf.tif" # Update this to your exact 5m Faustini tile filename
    OUTPUT_MASK = "F2_True_PSR_Mask_12_degrees.tif"
    
    if os.path.exists(INPUT_DEM):
        generate_micro_psr(INPUT_DEM, OUTPUT_MASK)
    else:
        print(f"[ERROR] Cannot find {INPUT_DEM}")