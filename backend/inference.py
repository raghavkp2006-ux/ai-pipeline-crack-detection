import os
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
import random
from typing import List, Dict, Any, Tuple, Union

# Attempt to import ultralytics for YOLOv11
try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    ULTRALYTICS_AVAILABLE = False

# Path to the trained YOLOv11 model (loaded securely via env variable)
MODEL_PATH = os.getenv("CRACK_MODEL_PATH", "best.pt")

# Load model if it exists
model = None
if ULTRALYTICS_AVAILABLE and os.path.exists(MODEL_PATH):
    # Load YOLOv11 model
    # Note: Ultralytics uses the same YOLO class for v8, v9, v10, v11
    model = YOLO(MODEL_PATH)
else:
    print(f"Warning: YOLO model not found at {MODEL_PATH} or ultralytics not installed. Using simulation mode.")


def estimate_physical_size(pixel_w: int, pixel_h: int, distance_mm: float = 1000.0, focal_length_px: float = 800.0) -> Tuple[float, float]:
    """
    Calculates the estimated real-world physical width and height of a defect 
    using a camera calibration approach inspired by Co-UDlabs/sewer_defects.
    
    Using the focal length in pixels simplifies the math by abstracting away 
    the sensor width and pixel pitch.
    
    Equation: Real_Size = (Pixel_Size * Distance) / Focal_Length_in_Pixels
    
    Args:
        pixel_w: Bounding box width in pixels.
        pixel_h: Bounding box height in pixels.
        distance_mm: Distance from the camera to the pipe surface in millimeters.
        focal_length_px: The camera's focal length represented in pixels.
        
    Returns:
        Tuple containing the estimated (width_cm, height_cm) in centimeters.
    """
    # Calculate real-world dimensions in millimeters
    real_w_mm = (pixel_w * distance_mm) / focal_length_px
    real_h_mm = (pixel_h * distance_mm) / focal_length_px
    
    # Convert millimeters to centimeters
    width_cm = round(real_w_mm / 10.0, 2)
    height_cm = round(real_h_mm / 10.0, 2)
    
    return width_cm, height_cm


def run_inference(image_input: Union[str, bytes]) -> Dict[str, Any]:
    """
    Runs YOLOv11 inference on the provided image and calculates defect sizing.
    
    Args:
        image_input: Path to the image file as a string, or image bytes.
        
    Returns:
        A dictionary containing:
        - "defects": List of detected defects with labels, confidences, pixel coords, sizes.
        - "annotated_image": The OpenCV image array with bounding boxes drawn.
    """
    if not CV2_AVAILABLE:
        # Extreme fallback if cv2 is not installed
        image_h, image_w = 480, 640
        annotated_image = None
    else:
        # Load the image using OpenCV
        if isinstance(image_input, str):
            image = cv2.imread(image_input)
            if image is None:
                raise ValueError(f"Could not read image at path: {image_input}")
        elif isinstance(image_input, bytes):
            nparr = np.frombuffer(image_input, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if image is None:
                raise ValueError("Could not decode image bytes.")
        else:
            raise TypeError("image_input must be a file path string or bytes.")
            
        image_h, image_w = image.shape[:2]
        annotated_image = image.copy()
    results_list = []
    
    if model is not None:
        # Run actual YOLOv11 inference
        results = model.predict(source=image, imgsz=640, conf=0.25)
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Bounding box pixel coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                
                conf = float(box.conf[0].cpu().numpy())
                cls_idx = int(box.cls[0].cpu().numpy())
                label = result.names[cls_idx]
                
                w_px = x2 - x1
                h_px = y2 - y1
                
                # Estimate physical size (defaulting to 1000mm distance, 800px focal length)
                width_cm, height_cm = estimate_physical_size(w_px, h_px)
                
                results_list.append({
                    "label": label,
                    "confidence_pct": round(conf * 100, 1),
                    "bbox_pixels": [x1, y1, x2, y2],
                    "physical_size_cm": {
                        "width": width_cm,
                        "height": height_cm
                    }
                })
                
                # Draw on annotated image
                if CV2_AVAILABLE and annotated_image is not None:
                    color = (0, 0, 255) if "shatter" in label.lower() else (0, 165, 255)
                    cv2.rectangle(annotated_image, (x1, y1), (x2, y2), color, 2)
                    text = f"{label} {conf*100:.0f}% ({max(width_cm, height_cm)}cm)"
                    cv2.putText(annotated_image, text, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    else:
        # SIMULATION MODE
        print("Running in simulation mode, generating fake defects.")
        labels = ["crack", "shatter", "fracture", "scuff"]
        num_defects = random.randint(1, 3)
        
        for _ in range(num_defects):
            w_px = random.randint(50, 200)
            h_px = random.randint(20, 150)
            
            x1 = random.randint(0, image_w - w_px)
            y1 = random.randint(0, image_h - h_px)
            x2 = x1 + w_px
            y2 = y1 + h_px
            
            conf = random.uniform(0.65, 0.98)
            label = random.choice(labels)
            
            width_cm, height_cm = estimate_physical_size(w_px, h_px)
            
            results_list.append({
                "label": label,
                "confidence_pct": round(conf * 100, 1),
                "bbox_pixels": [x1, y1, x2, y2],
                "physical_size_cm": {
                    "width": width_cm,
                    "height": height_cm
                }
            })
            
            # Draw on annotated image
            if CV2_AVAILABLE and annotated_image is not None:
                color = (0, 0, 255) if label == "shatter" else (0, 165, 255)
                cv2.rectangle(annotated_image, (x1, y1), (x2, y2), color, 2)
                text = f"{label} {conf*100:.0f}% ({max(width_cm, height_cm)}cm)"
                cv2.putText(annotated_image, text, (x1, max(20, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    return {
        "defects": results_list,
        "annotated_image": annotated_image
    }
