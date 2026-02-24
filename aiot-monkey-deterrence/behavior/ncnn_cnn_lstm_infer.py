import ncnn
import numpy as np
import cv2

class NCNNCnnLstmInference:
    def __init__(self, model_path_bin, model_path_param=None, sequence_length=16, img_size=(224, 224)):
        if model_path_param is None:
            model_path_param = model_path_bin.replace(".bin", ".param")
            
        self.net = ncnn.Net()
        self.net.load_param(model_path_param)
        self.net.load_model(model_path_bin)
        
        self.seq_len = sequence_length
        self.img_size = img_size
        self.frame_buffer = []
        
        self.input_name = "input" # Guessing, might be "images" or "input.1"
        # Try to find input name from param? Hard in python without parsing. Standard ONNX usually "input" or "input.1"
        # Often "images" for ultralytics, but for custom CNN-LSTM it varies.
        # I'll default to "input" but provide ability to set.
        # Actually, let's look at the param file if we could... but we can't easily.
        # safe bet: existing code said `self.session.get_inputs()[0].name`.
        # If the user converted onnx->ncnn, the name is likely preserved.
        
        # Based on param file inspection
        self.input_name = "in0"
        self.output_name = "out0" 

    def preprocess(self, frame):
        # Resize
        img = cv2.resize(frame, self.img_size)
        # NCNN typically expects 0-255 inputs if using from_pixels, but if we need to stack, we might need manual float array.
        return img

    def infer(self, frame, buffer=None):
        """
        Add frame to buffer and run inference if buffer is full.
        Args:
            frame: Preprocessed ROI
            buffer: Optional list to store sequence (for multi-tracking)
        """
        target_buffer = buffer if buffer is not None else self.frame_buffer
        
        processed = self.preprocess(frame)
        target_buffer.append(processed)
        
        if len(target_buffer) > self.seq_len:
            target_buffer.pop(0)
            
        if len(target_buffer) == self.seq_len:
            # We need to construct the input Mat
            h, w = self.img_size
            c = 3
            
            # Buffer: [ (H,W,3), (H,W,3) ... ]
            try:
                np_buffer = np.array(target_buffer) # (Seq, H, W, 3)
            except ValueError:
                target_buffer.clear()
                return None
            
            # Normalize to 0-1 float usually required for custom models
            np_buffer = np_buffer.astype(np.float32) / 255.0
            
            # Transpose to (Seq, C, H, W)
            np_buffer = np.transpose(np_buffer, (0, 3, 1, 2))
            
            # Reshape to (Seq*C, H, W)
            np_input = np_buffer.reshape(-1, h, w)
            
            # NCNN Mat from numpy
            mat_in = ncnn.Mat(np_input)
            
            ex = self.net.create_extractor()
            ex.input(self.input_name, mat_in)
            
            ret, mat_out = ex.extract(self.output_name)
            
            if ret != 0:
                return None
                
            probs = np.array(mat_out)
            
            # Softmax
            if np.max(probs) > 1.0 or np.min(probs) < 0.0:
                 e_x = np.exp(probs - np.max(probs))
                 probs = e_x / e_x.sum()
                 
            return probs
            
        return None
