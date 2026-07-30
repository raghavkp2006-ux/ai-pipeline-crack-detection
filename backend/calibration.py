import argparse
import os

def calibrate_from_reference_object(known_object_width_mm: float, pixel_width_measured: float, distance_mm: float) -> float:
    """
    Computes the correct focal_length_px given a reference object of known physical size 
    photographed at a known distance.
    
    Equation: Focal_Length_px = (pixel_width * distance_mm) / known_object_width_mm
    
    Args:
        known_object_width_mm: The physical width of the reference object in mm.
        pixel_width_measured: The width of the object in the image in pixels.
        distance_mm: The distance from the camera to the object in mm.
        
    Returns:
        The calculated focal length in pixels.
    """
    if known_object_width_mm <= 0:
        raise ValueError("Known object width must be greater than 0.")
        
    focal_length_px = (pixel_width_measured * distance_mm) / known_object_width_mm
    return focal_length_px

def main():
    parser = argparse.ArgumentParser(description="Calibrate rover camera focal length using a reference object.")
    parser.add_argument("--obj-width", type=float, required=True, help="Physical width of the reference object in mm")
    parser.add_argument("--px-width", type=float, required=True, help="Measured width of the object in pixels in the image")
    parser.add_argument("--dist", type=float, required=True, help="Distance from camera to the object in mm")
    
    args = parser.parse_args()
    
    try:
        fl_px = calibrate_from_reference_object(args.obj_width, args.px_width, args.dist)
        print("--- Camera Calibration Result ---")
        print(f"Calculated Focal Length : {fl_px:.2f} pixels")
        print("\nPlease update your environment variables:")
        print(f"ROVER_DISTANCE_MM={args.dist}")
        print(f"ROVER_FOCAL_LENGTH_PX={fl_px:.2f}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
