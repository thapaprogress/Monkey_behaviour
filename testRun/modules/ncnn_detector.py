import ncnn
import numpy as np
import cv2

class NCNNMonkeyDetector:
    def __init__(self, model_path_bin, model_path_param=None, conf_thres=0.5, nms_thres=0.45, target_size=640):
        if model_path_param is None:
            # Assume param file is simply .bin replaced with .param
            model_path_param = model_path_bin.replace(".bin", ".param")
            
        self.net = ncnn.Net()
        
        # Load params first, then bin
        self.net.load_param(model_path_param)
        self.net.load_model(model_path_bin)
        
        self.conf_thres = conf_thres
        self.nms_thres = nms_thres
        self.target_size = target_size
        
        # Check input/output naming if possible, but usually "images" and "output0" for YOLOv8
        self.input_name = "in0"
        self.output_name = "out0"

    def detect(self, frame):
        """
        Detect monkeys in the frame using NCNN.
        Returns:
            boxes (list): List of [x1, y1, x2, y2, conf, cls]
        """
        img_h, img_w = frame.shape[:2]
        
        # Preprocess
        mat_in = ncnn.Mat.from_pixels_resize(
            frame, 
            ncnn.Mat.PixelType.PIXEL_BGR2RGB, 
            img_w, 
            img_h, 
            self.target_size, 
            self.target_size
        )
        
        # Normalization (YOLOv8 standard: 0-255 -> 0-1)
        # mean=0, norm=1/255.0
        mean_vals = [0.0, 0.0, 0.0]
        norm_vals = [1/255.0, 1/255.0, 1/255.0]
        mat_in.substract_mean_normalize(mean_vals, norm_vals)
        
        # Inference
        ex = self.net.create_extractor()
        ex.input(self.input_name, mat_in)
        
        ret, mat_out = ex.extract(self.output_name)
        if ret != 0:
            print("NCNN Inference failed")
            return []

        # Post-Process
        # Output is usually (1, 84, 8400) -> (Batch, 4+Classes, Anchors)
        # We need to flatten and process
        
        preds = np.array(mat_out).flatten()
        
        # Calculate anchors dynamically based on target size
        # YOLOv8 anchors: sum([ (size/8)**2, (size/16)**2, (size/32)**2 ])
        # For 640: 80^2 + 40^2 + 20^2 = 6400 + 1600 + 400 = 8400
        # For 320: 40^2 + 20^2 + 10^2 = 1600 + 400 + 100 = 2100
        stride8 = self.target_size // 8
        stride16 = self.target_size // 16
        stride32 = self.target_size // 32
        num_anchors = (stride8**2) + (stride16**2) + (stride32**2)

        if len(preds) % num_anchors == 0:
            num_channels = len(preds) // num_anchors
            preds = preds.reshape(num_channels, num_anchors).T 
        else:
             # Fallback: try to guess num_anchors if standard calculation fails
             print(f"Warning: Calculated anchors {num_anchors} does not match output size {len(preds)}")
             # Often output is (C, H*W) where H*W are anchors. 
             # Let's try to see if we can find a common C (like 5, 80, 84, etc)
             found = False
             for c_est in [5, 80, 84, 116]: # 116 = 4 box + 80 class + 32 mask? No, 84 is box+class for COCO
                 if len(preds) % c_est == 0:
                     num_channels = c_est
                     num_anchors = len(preds) // num_est
                     preds = preds.reshape(num_channels, num_anchors).T
                     found = True
                     break
             if not found:
                 print(f"Error: NCNN output size {len(preds)} shape unknown.")
                 return [] 
        # Now (num_anchors, num_channels)
        
        boxes = []
        confidences = []
        class_ids = []
        
        # Scale factors
        scale_w = img_w / self.target_size
        scale_h = img_h / self.target_size
        
        # Iterate and filter
        # Format: [x, y, w, h, class_scores...]
        
        for i in range(num_anchors):
            row = preds[i]
            
            # Find max class score
            classes_scores = row[4:]
            if len(classes_scores) == 0:
                 # Backup if format is different (e.g. conf + class_prob?)
                 # YOLOv8 default is [x,y,w,h, class1, class2...] (no obj_conf)
                 pass
            
            class_id = np.argmax(classes_scores)
            confidence = classes_scores[class_id]
            
            if confidence > self.conf_thres:
                cx, cy, w, h = row[0], row[1], row[2], row[3]
                
                # Restore coords to original image
                x1 = (cx - w/2) * scale_w
                y1 = (cy - h/2) * scale_h
                x2 = (cx + w/2) * scale_w
                y2 = (cy + h/2) * scale_h
                
                boxes.append([x1, y1, x2, y2])
                confidences.append(float(confidence))
                class_ids.append(int(class_id))
                
        # NMS
        indices = cv2.dnn.NMSBoxes(boxes, confidences, self.conf_thres, self.nms_thres)
        
        final_detections = []
        if len(indices) > 0:
            for i in indices.flatten():
                x1, y1, x2, y2 = boxes[i]
                conf = confidences[i]
                cls = class_ids[i]
                final_detections.append([x1, y1, x2, y2, conf, cls])
                
        return final_detections
