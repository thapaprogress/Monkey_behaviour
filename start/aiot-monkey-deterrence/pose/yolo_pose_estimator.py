from ultralytics import YOLO
import numpy as np

class PoseEstimator:
    def __init__(self, model_path, conf_thres=0.5):
        self.model = YOLO(model_path)
        self.conf_thres = conf_thres

    def estimate(self, frame, roi_box=None):
        """
        Estimate pose ensuring consistent 17 keypoints.
        Args:
            frame: Image/Frame
            roi_box: Optional [x1, y1, x2, y2] to crop before estimation
        Returns:
            keypoints (np.ndarray): (17, 3) array [x, y, conf]
        """
        img = frame
        offset_x, offset_y = 0, 0
        
        if roi_box is not None:
             x1, y1, x2, y2 = map(int, roi_box)
             img = frame[y1:y2, x1:x2]
             offset_x, offset_y = x1, y1
             
        if img.size == 0:
            return None

        results = self.model(img, verbose=False, conf=self.conf_thres)
        
        # Taking the highest confidence pose if multiple persons/monkeys detected in ROI
        best_kpts = None
        max_conf = -1

        for r in results:
            if r.keypoints is not None and len(r.keypoints.data) > 0:
                # r.keypoints.data is (N, 17, 3)
                for kpts in r.keypoints.data:
                    # Calculate average confidence
                    conf = kpts[:, 2].mean().item()
                    if conf > max_conf:
                        max_conf = conf
                        best_kpts = kpts.cpu().numpy() # (17, 3)

        if best_kpts is not None:
            # Add offsets back if we cropped
            best_kpts[:, 0] += offset_x
            best_kpts[:, 1] += offset_y
            return best_kpts
        
        return None
