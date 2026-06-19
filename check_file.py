import rasterio

with rasterio.open("LM8_final_adj_5mpp_surf.tif") as src:
    print("Your Image Boundaries (in Meters):")
    print(f"Left X:   {src.bounds.left:.2f}")
    print(f"Right X:  {src.bounds.right:.2f}")
    print(f"Bottom Y: {src.bounds.bottom:.2f}")
    print(f"Top Y:    {src.bounds.top:.2f}")
