import onnxruntime as ort
import numpy as np
import cv2
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class BehaviorClassifier:
    def __init__(self, model_path=None):
        self.model_path = model_path or config.CNN_LSTM_MODEL_PATH
        print(f"Loading Behavior Classification Model from: {self.model_path}")
        
        self.session = None
        try:
            if os.path.exists(self.model_path):
                self.session = ort.InferenceSession(self.model_path)
                self.input_name = self.session.get_inputs()[0].name
                self.input_shape = self.session.get_inputs()[0].shape
                print(f"Model Input Shape: {self.input_shape}")
            else:
                print(f"Warning: Model file not found at {self.model_path}")
        except Exception as e:
            print(f"Error loading ONNX model: {e}")

    def preprocess(self, frames):
        """
        Preprocesses a list of frame crops for the model.
        Args:
            frames: list of numpy arrays (images)
        Returns:
            input_tensor: numpy array matching model input shape
        """
        # Assumptions based on typical CNN-LSTM requirements:
        # Resize to standard size (e.g., 224x224)
        # Normalize to [0, 1] OR specific mean/std
        # Stack to create sequence
        
        target_size = (224, 224) # Standard for ResNet backbones
        processed_frames = []
        
        for frame in frames:
            # Resize
            img = cv2.resize(frame, target_size)
            # Normalize (assuming 0-1 float input, adjust if model needs standard ImageNet mean/std)
            img = img.astype(np.float32) / 255.0
            # Transpose if model expects Channel First (C, H, W)
            img = np.transpose(img, (2, 0, 1)) 
            processed_frames.append(img)
            
        # Stack frames: (Sequence, Channels, Height, Width)
        input_tensor = np.array(processed_frames)
        
        # Add Batch Dimension: (1, Sequence, C, H, W)
        input_tensor = np.expand_dims(input_tensor, axis=0)
        
        return input_tensor.astype(np.float32)

    def classify_sequence(self, frames):
        """
        Classifies a sequence of frames.
        Returns:
            probabilities: list/array of probabilities for each behavior class
        """
        if self.session is None:
            # Return dummy probabilities if model is missing (for testing pipeline)
            # return [0.1, 0.1, 0.1, 0.1, 0.6] # Default to high vigilance/other
            # Better to return uniform or None
            return None

        try:
            input_tensor = self.preprocess(frames)
            
            # Check if input sequence length likely matches expected shape
            # (Assuming dynamic axes or fixed 16 frames)
            
            outputs = self.session.run(None, {self.input_name: input_tensor})
            
            # Output is typically shape (1, NumClasses)
            probs = outputs[0][0] # Get first batch item
            
            # Apply Softmax if not already applied by model (paper says Softmax is final layer)
            # But ONNX often includes it. If raw logits, we'd need:
            # probs = np.exp(probs) / np.sum(np.exp(probs))
            
            return probs
            
        except Exception as e:
            print(f"Inference error: {e}")
            return None
