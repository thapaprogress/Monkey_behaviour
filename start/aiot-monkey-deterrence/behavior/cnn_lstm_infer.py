import onnxruntime as ort
import numpy as np
import cv2

class CNNLSTMInference:
    def __init__(self, model_path, sequence_length=16, img_size=(224, 224)):
        self.session = ort.InferenceSession(model_path)
        self.seq_len = sequence_length
        self.img_size = img_size # h, w
        self.frame_buffer = []

        # Inspect model input
        self.input_name = self.session.get_inputs()[0].name
        self.input_shape = self.session.get_inputs()[0].shape
        # Expecting something like [Batch, Seq, Chan, H, W] or [Batch, Chan, Seq, H, W]
        print(f"CNN-LSTM Input Name: {self.input_name}, Shape: {self.input_shape}")

    def preprocess(self, frame):
        # Resize and Check channels
        img = cv2.resize(frame, self.img_size)
        img = img.astype(np.float32) / 255.0
        # Transpose to Channel First (C, H, W)
        img = np.transpose(img, (2, 0, 1))
        # Normalize? Assuming standard ImageNet or simple 0-1
        return img

    def infer(self, frame, buffer=None):
        """
        Add frame to buffer and run inference if buffer is full.
        Args:
            frame: Preprocessed ROI
            buffer: Optional list to store sequence (for multi-tracking)
        Returns:
            probs: (5,) np.array or None if buffering
        """
        target_buffer = buffer if buffer is not None else self.frame_buffer
        
        processed = self.preprocess(frame)
        target_buffer.append(processed)
        
        if len(target_buffer) > self.seq_len:
            target_buffer.pop(0)
            
        if len(target_buffer) == self.seq_len:
            # Batch dimension [1, Seq, C, H, W] or [1, C, Seq, H, W]
            try:
                inp = np.array(target_buffer) 
            except ValueError:
                # Shape mismatch (e.g. mixed NCNN/Standard frames)
                target_buffer.clear()
                return None
            
            # ... (rest of the logic)
            if len(self.input_shape) == 5 and self.input_shape[2] == self.seq_len:
                 inp = np.transpose(inp, (1, 0, 2, 3)) # (C, Seq, H, W)
                 inp = np.expand_dims(inp, axis=0)
            elif len(self.input_shape) == 5 and self.input_shape[1] == self.seq_len:
                 inp = np.expand_dims(inp, axis=0)
            else:
                 inp = np.expand_dims(inp, axis=0)

            outputs = self.session.run(None, {self.input_name: inp})
            probs = outputs[0][0] 
            
            if np.max(probs) > 1.0 or np.min(probs) < 0.0:
                e_x = np.exp(probs - np.max(probs))
                probs = e_x / e_x.sum()
                
            return probs
            
        return None
