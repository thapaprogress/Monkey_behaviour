import ncnn
import numpy as np
import cv2

class NCNNPoseEstimator:
    def __init__(self, model_path_bin, model_path_param=None, conf_thres=0.5, target_size=640):
        if model_path_param is None:
            model_path_param = model_path_bin.replace(".bin", ".param")
            
        self.net = ncnn.Net()
        self.net.load_param(model_path_param)
        self.net.load_model(model_path_bin)
        
        self.conf_thres = conf_thres
        self.target_size = target_size
        
        # Identified from .param file: in0 and out0
        self.input_name = "in0" 
        self.output_name = "out0"

    def estimate(self, frame, roi_box=None):


        """
        Estimate pose ensuring consistent 17 keypoints.
        """
        img = frame
        offset_x, offset_y = 0, 0
        
        if roi_box is not None:
             x1, y1, x2, y2 = map(int, roi_box)
             # Ensure within bounds
             h, w = frame.shape[:2]
             x1 = max(0, x1)
             y1 = max(0, y1)
             x2 = min(w, x2)
             y2 = min(h, y2)
             
             if x1 >= x2 or y1 >= y2:
                 return None
                 
             img = frame[y1:y2, x1:x2]
             offset_x, offset_y = x1, y1
             
        if img is None or img.size == 0:
            return None

        img_h, img_w = img.shape[:2]
        
        # Preprocess
        mat_in = ncnn.Mat.from_pixels_resize(
            img, 
            ncnn.Mat.PixelType.PIXEL_BGR2RGB, 
            img_w, 
            img_h, 
            self.target_size, 
            self.target_size
        )
        
        mean_vals = [0.0, 0.0, 0.0]
        norm_vals = [1/255.0, 1/255.0, 1/255.0]
        mat_in.substract_mean_normalize(mean_vals, norm_vals)
        
        ex = self.net.create_extractor()
        ex.input(self.input_name, mat_in)
        ret, mat_out = ex.extract(self.output_name)
        
        if ret != 0:
            return None
            
        preds = np.array(mat_out).flatten()
        
        # Grid Decoding logic for YOLOv8-Pose
        strides = [8, 16, 32]
        grids = []
        for s in strides:
            grid_w = self.target_size // s
            grid_h = self.target_size // s
            for y in range(grid_h):
                for x in range(grid_w):
                    grids.append((x, y, s))
        
        num_anchors = len(grids)
        if len(preds) % num_anchors == 0:
            num_channels = len(preds) // num_anchors
        else:
            return None

        preds = preds.reshape(num_channels, num_anchors).T 
        
        scale_w = img_w / self.target_size
        scale_h = img_h / self.target_size
        
        best_kpts = None
        max_conf = -1
        
        def sigmoid(x):
            return 1.0 / (1.0 + np.exp(-x))

        for i in range(num_anchors):
            row = preds[i]
            grid_x, grid_y, stride = grids[i]
            
            score = row[4]
            # YOLOv8 outputs are often raw, requiring sigmoid
            if score < -10 or score > 10:
                 score = sigmoid(score)
            
            if score > self.conf_thres:
                # Keypoints usually start at index 5
                kpts_raw = row[5:5+51].reshape(17, 3).copy()
                
                # Decoding: coords are typically relative to anchor grid
                for j in range(17):
                    # Coordinate Decoding (YOLOv8 standard for pose)
                    kx = (kpts_raw[j, 0] * 2.0 - 0.5 + grid_x) * stride
                    ky = (kpts_raw[j, 1] * 2.0 - 0.5 + grid_y) * stride
                    kconf = sigmoid(kpts_raw[j, 2])
                    
                    # Scale to original image and add ROI offset
                    kpts_raw[j, 0] = (kx * scale_w) + offset_x
                    kpts_raw[j, 1] = (ky * scale_h) + offset_y
                    kpts_raw[j, 2] = kconf
                
                if score > max_conf:
                    max_conf = score
                    best_kpts = kpts_raw
        
        return best_kpts

