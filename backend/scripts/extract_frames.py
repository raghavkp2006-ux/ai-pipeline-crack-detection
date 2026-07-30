import os
import cv2
import argparse
from pathlib import Path

def crop_overlay_from_frame(frame, top_percent=8.0, bottom_percent=8.0):
    """
    Crops the top and bottom margins of a frame to remove burned-in text overlays.
    Args:
        frame: OpenCV image array.
        top_percent: Percentage of height to crop from the top.
        bottom_percent: Percentage of height to crop from the bottom.
    Returns:
        Cropped OpenCV image array.
    """
    height, width = frame.shape[:2]
    top_crop = int(height * (top_percent / 100.0))
    bottom_crop = int(height * (bottom_percent / 100.0))
    
    # Crop the frame vertically
    cropped_frame = frame[top_crop:height - bottom_crop, :]
    return cropped_frame

def extract_frames_from_video(video_path, output_dir, fps=1.0, crop_overlay=False, top_crop=8.0, bottom_crop=8.0):
    """
    Extracts frames from a video file at a specified FPS interval.
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"Error: Could not open video {video_path}")
        return 0, 0

    video_fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration_sec = total_frames / video_fps if video_fps > 0 else 0
    
    # Calculate how many frames to skip to achieve the desired extraction FPS
    frame_interval = int(video_fps / fps) if fps > 0 else 1
    if frame_interval < 1:
        frame_interval = 1

    extracted_count = 0
    current_frame = 0

    video_name = Path(video_path).stem
    vid_out_dir = Path(output_dir) / video_name
    vid_out_dir.mkdir(parents=True, exist_ok=True)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if current_frame % frame_interval == 0:
            if crop_overlay:
                frame = crop_overlay_from_frame(frame, top_percent=top_crop, bottom_percent=bottom_crop)
            
            out_filename = vid_out_dir / f"frame_{extracted_count + 1:04d}.jpg"
            cv2.imwrite(str(out_filename), frame)
            extracted_count += 1

        current_frame += 1

    cap.release()
    return duration_sec, extracted_count

def main():
    parser = argparse.ArgumentParser(description="Extract frames from rover footage videos.")
    parser.add_argument("--fps", type=float, default=1.0, help="Frames per second to extract (default: 1.0)")
    parser.add_argument("--crop-overlay", action="store_true", help="Crop top and bottom to remove text overlays")
    parser.add_argument("--top-crop", type=float, default=8.0, help="Top crop percentage (default: 8.0)")
    parser.add_argument("--bottom-crop", type=float, default=8.0, help="Bottom crop percentage (default: 8.0)")
    
    args = parser.parse_args()

    input_dir = Path("own_footage")
    output_dir = Path("own_footage_frames")
    
    if not input_dir.exists():
        print(f"Directory {input_dir} does not exist. Creating it...")
        input_dir.mkdir(parents=True, exist_ok=True)
        print("Please place your video files in own_footage/ and run this script again.")
        return

    video_extensions = {".mp4", ".avi", ".mov"}
    video_files = [f for f in input_dir.iterdir() if f.is_file() and f.suffix.lower() in video_extensions]

    if not video_files:
        print("No video files found, treating own_footage/ as still images.")
        return

    print(f"Found {len(video_files)} video(s). Extracting frames at {args.fps} FPS...")
    if args.crop_overlay:
        print(f"Overlay cropping enabled: Top {args.top_crop}%, Bottom {args.bottom_crop}%")

    total_duration = 0
    total_extracted = 0

    for vid_file in video_files:
        print(f"Processing {vid_file.name}...")
        duration, count = extract_frames_from_video(
            vid_file, output_dir, 
            fps=args.fps, 
            crop_overlay=args.crop_overlay,
            top_crop=args.top_crop,
            bottom_crop=args.bottom_crop
        )
        total_duration += duration
        total_extracted += count

    print("\n--- Extraction Summary ---")
    print(f"Total Video Duration : {total_duration:.2f} seconds")
    print(f"Total Frames Extracted : {total_extracted}")
    print(f"Output Directory       : {output_dir.absolute()}")

if __name__ == "__main__":
    main()
