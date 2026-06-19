import os
import rasterio
import matplotlib.pyplot as plt

def view_psr_mask(mask_path):
    """
    Opens and visually plots the binary PSR mask.
    """
    print(f"Loading image: {mask_path}...")
    
    with rasterio.open(mask_path) as src:
        # Read the first band (our binary mask)
        mask_array = src.read(1)
        
    # Set up the plot window
    plt.figure(figsize=(10, 10))
    
    # Display the array. We use a 'gray' colormap: 
    # 0 (Sunlit) becomes Black, 1 (PSR) becomes White.
    plt.imshow(mask_array, cmap='gray')
    
    # Add labels and formatting
    plt.title("Permanently Shadowed Regions (PSR) - Faustini F2", fontsize=14)
    plt.colorbar(label="0 = Sunlit Space, 1 = Permanent Shadow", fraction=0.046, pad=0.04)
    
    print("Opening visualizer window...")
    # This command actually opens the interactive window
    plt.show()

# --- Execution ---
if __name__ == "__main__":
    MASK_FILE = "F2_True_PSR_Mask.tif"
    
    if os.path.exists(MASK_FILE):
        view_psr_mask(MASK_FILE)
    else:
        print(f"[ERROR] Cannot find {MASK_FILE}")