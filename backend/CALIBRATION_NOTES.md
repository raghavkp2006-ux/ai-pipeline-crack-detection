# Camera Calibration Guide for Physical Size Estimation

To accurately estimate the physical dimensions (in centimeters or millimeters) of detected cracks and defects, the system needs to know two critical values specific to your rover's camera rig:
1. **Distance to the pipe wall** (`ROVER_DISTANCE_MM`)
2. **The camera's focal length in pixels** (`ROVER_FOCAL_LENGTH_PX`)

Instead of guessing these values or reading data sheets, you can calibrate them empirically using a known reference object.

## How to Calibrate

### Step 1: Photograph a Reference Object
Place an object of **known width** (e.g., a ruler, a calibration checkerboard, or a standard-sized coin/marker) against a wall. 
Position your rover's camera at the **exact standoff distance** it will maintain from the pipe wall during actual operation. 
Take a picture.

### Step 2: Measure the Object in Pixels
Open the picture in any image editor (like Paint, Photoshop, or an online tool).
Measure the width of the reference object in the image in **pixels**.

### Step 3: Run the Calibration Script
Navigate to the `backend` directory in your terminal and run the calibration script, passing in the values you just collected.

**Example Command:**
Let's say you photographed a 150mm ruler from 1000mm away, and in the image, the ruler is 600 pixels wide.

```bash
python calibration.py --obj-width 150 --px-width 600 --dist 1000
```

**Output:**
```
--- Camera Calibration Result ---
Calculated Focal Length : 4000.00 pixels

Please update your environment variables:
ROVER_DISTANCE_MM=1000.0
ROVER_FOCAL_LENGTH_PX=4000.00
```

### Step 4: Update Your Environment Variables
Open `backend/.env` and add/update the outputted variables:
```env
ROVER_DISTANCE_MM=1000.0
ROVER_FOCAL_LENGTH_PX=4000.0
```

The inference engine (`inference.py`) will automatically read these values the next time it starts, resulting in highly accurate physical defect size estimations!
