import ncnn
import numpy as np
import os

models = [
    "monkey.ncnn.bin",
    "yolov8n_pose.ncnn.bin"
]

base_path = r"c:\Users\BishwajyotiChaudhary\Desktop\raspberry\raspberry\aiot-monkey-deterrence\models"

for m in models:
    print(f"--- Checking {m} ---")
    net = ncnn.Net()
    param_path = os.path.join(base_path, m.replace(".bin", ".param"))
    bin_path = os.path.join(base_path, m)
    
    try:
        net.load_param(param_path)
        net.load_model(bin_path)
        
        ex = net.create_extractor()
        # Create dummy input
        mat_in = ncnn.Mat(640, 640, 3)
        mat_in.fill(0)
        
        # Use common names
        ex.input("in0", mat_in)
        ret, mat_out = ex.extract("out0")
        
        if ret == 0:
            print(f"Output shape: c={mat_out.c}, h={mat_out.h}, w={mat_out.w}")
            print(f"Total elements: {mat_out.c * mat_out.h * mat_out.w}")
        else:
            print("Extraction failed for in0/out0")
            # Try finding blob names
            # (In python we can't easily iterate blobs in ncnn.Net)
            pass
    except Exception as e:
        print(f"Error: {e}")
