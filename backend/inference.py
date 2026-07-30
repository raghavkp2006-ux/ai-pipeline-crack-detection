"""
Simulation Mode Notice:
Simulation mode is strictly for local dev/testing without a trained model file present.
It must be explicitly enabled via DCS_ALLOW_SIMULATION=true in your environment.
It must NEVER be enabled in any deployed/production environment because it silently 
fabricates defect detections, which is a critical risk.
"""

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

class ModelNotAvailableError(Exception):
    pass

MODEL_LOAD_ERROR: Union[str, None] = None
ALLOW_SIMULATION: bool = os.getenv("DCS_ALLOW_SIMULATION", "false").lower() == "true"

# Load model if it exists
model = None
if not ULTRALYTICS_AVAILABLE:
    MODEL_LOAD_ERROR = "ultralytics not installed"
elif not os.path.exists(MODEL_PATH):
    MODEL_LOAD_ERROR = f"model file not found at {MODEL_PATH}"
else:
    try:
        # Load YOLOv11 model
        # Note: Ultralytics uses the same YOLO class for v8, v9, v10, v11
        model = YOLO(MODEL_PATH)
    except Exception as e:
        MODEL_LOAD_ERROR = f"Exception from YOLO(): {str(e)}"

if model is None:
    print(f"Warning: YOLO model not loaded. Reason: {MODEL_LOAD_ERROR}. Simulation allowed: {ALLOW_SIMULATION}")


def get_model_status() -> dict:
    return {
        "model_loaded": model is not None,
        "model_path": MODEL_PATH,
        "mode": "live" if model is not None else "simulation",
        "model_load_error": MODEL_LOAD_ERROR,
        "simulation_allowed": ALLOW_SIMULATION
    }


def estimate_physical_size(pixel_w: int, pixel_h: int) -> Tuple[float, float]:
    """
    Calculates the estimated real-world physical width and height of a defect 
    using a camera calibration approach inspired by Co-UDlabs/sewer_defects.
    
    Using the focal length in pixels simplifies the math by abstracting away 
    the sensor width and pixel pitch.
    
    Equation: Real_Size = (Pixel_Size * Distance) / Focal_Length_in_Pixels
    
    Args:
        pixel_w: Bounding box width in pixels.
        pixel_h: Bounding box height in pixels.
        
    Returns:
        A tuple of (physical_width_cm, physical_height_cm).
    """
    # Read calibration from environment or fallback to defaults
    distance_mm = float(os.getenv("ROVER_DISTANCE_MM", "1000.0"))
    focal_length_px = float(os.getenv("ROVER_FOCAL_LENGTH_PX", "800.0"))

    if focal_length_px <= 0:
        return 0.0, 0.0
        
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
    is_simulated = False
    
    if model is not None:
        # Run actual YOLOv11 inference
        results = model.predict(source=image, imgsz=640, conf=0.15, device="cpu")
        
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
        if not ALLOW_SIMULATION:
            raise ModelNotAvailableError(MODEL_LOAD_ERROR or "Model not loaded and reason unknown")
            
        import logging
        logging.error("!!! PRODUCTION WARNING !!! Simulated defect data is being returned instead of real inference. MUST NOT BE USED IN PRODUCTION!")
        
        # SIMULATION MODE
        print("\n" + "!" * 60)
        print("!!! PRODUCTION WARNING !!! CRITICAL WARNING: Running in simulation mode!")
        print("This fabricates defect detections and MUST NOT be used in production.")
        print("!" * 60 + "\n")
        
        is_simulated = True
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
        "annotated_image": annotated_image,
        "simulated": is_simulated
    }
