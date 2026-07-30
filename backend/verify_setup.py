import os
import sys
import argparse
import csv
from pathlib import Path
from dotenv import load_dotenv

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

try:
    import torch
except ImportError:
    torch = None

try:
    import ultralytics
except ImportError:
    ultralytics = None

TARGET_EPOCHS = 50
EXPECTED_CLASSES = {"crack", "shatter", "fracture", "scuff"}

class SetupVerifier:
    def __init__(self):
        self.passes = []
        self.warnings = []
        self.fails = []
        self.checks = []

    def log_pass(self, msg):
        formatted = f"✅ PASS: {msg}"
        print(formatted)
        self.passes.append(msg)
        self.checks.append(formatted)

    def log_warn(self, msg):
        formatted = f"⚠️ WARNING: {msg}"
        print(formatted)
        self.warnings.append(msg)
        self.checks.append(formatted)

    def log_fail(self, msg):
        formatted = f"❌ FAIL: {msg}"
        print(formatted)
        self.fails.append(msg)
        self.checks.append(formatted)

    def print_section(self, title):
        print(f"\n{'-'*50}\n{title}\n{'-'*50}")

    def run_all(self):
        parser = argparse.ArgumentParser(description="DCS System Pre-flight Check")
        parser.add_argument("--test-image", type=str, help="Path to test image for live inference smoke test")
        args = parser.parse_args()

        base_dir = Path(__file__).parent.resolve()
        
        # Load .env relative to backend/ (where this script is)
        env_path = base_dir / ".env"
        load_dotenv(dotenv_path=env_path)
        
        # 1. Check GPU
        self.print_section("1. GPU Availability Check")
        if torch is None:
            self.log_fail("PyTorch is not installed")
        else:
            if torch.cuda.is_available():
                device_name = torch.cuda.get_device_name(0)
                cuda_version = torch.version.cuda
                self.log_pass(f"GPU detected: {device_name} (CUDA {cuda_version})")
            else:
                self.log_pass("No GPU detected — will run on CPU")

        # 2. Check training completion
        self.print_section("2. Training Completion Check")
        runs_dir = base_dir / "runs" / "detect" / "pipeline_defect_model"
        runs_best_pt = runs_dir / "weights" / "best.pt"
        runs_last_pt = runs_dir / "weights" / "last.pt"
        results_csv = runs_dir / "results.csv"

        training_best_exists = runs_best_pt.exists()
        training_last_exists = runs_last_pt.exists()

        if not training_best_exists:
            self.log_fail("Training incomplete or not run — best.pt not found")
        else:
            self.log_pass(f"Training best.pt found at {runs_best_pt}")
            if training_last_exists:
                self.log_pass(f"Training last.pt found at {runs_last_pt}")

        if not results_csv.exists():
            self.log_warn("No results.csv found — cannot confirm training completed all epochs")
        else:
            try:
                with open(results_csv, "r") as f:
                    reader = csv.reader(f)
                    header = next(reader)
                    last_row = None
                    for row in reader:
                        # Skip empty lines
                        if row and len(row) > 0:
                            last_row = row
                    
                    if last_row is not None:
                        # Assuming first column is epoch number
                        epoch_str = last_row[0].strip()
                        try:
                            # YOLO results often have epochs starting from 1 (or 0)
                            last_epoch = int(float(epoch_str))
                            self.log_pass(f"Training completed epochs: {last_epoch} vs TARGET {TARGET_EPOCHS}")
                        except ValueError:
                            self.log_warn(f"Could not parse epoch number from results.csv: '{epoch_str}'")
                    else:
                        self.log_warn("results.csv is empty")
            except Exception as e:
                self.log_warn(f"Failed to read results.csv: {e}")

        # 3. Check deployed model
        self.print_section("3. Deployed Model Check")
        deployed_model_path_env = os.environ.get("CRACK_MODEL_PATH", "best.pt")
        deployed_model_file = Path(deployed_model_path_env)
        if not deployed_model_file.is_absolute():
            deployed_model_file = base_dir / deployed_model_file

        if not deployed_model_file.exists():
            self.log_fail(f"Deployed model not found at {deployed_model_file}")
        else:
            self.log_pass(f"Deployed model found at {deployed_model_file}")
            
            if training_best_exists:
                deployed_mtime = deployed_model_file.stat().st_mtime
                training_mtime = runs_best_pt.stat().st_mtime
                if deployed_mtime < training_mtime:
                    self.log_warn("Deployed model is older than training output. It might not have been re-copied after a later training run.")
                else:
                    self.log_pass("Deployed model is up-to-date with training output.")

        # 4. Load and validate
        self.print_section("4. Load and Validate Deployed Model")
        if not deployed_model_file.exists():
            self.log_fail("Cannot validate model because file is missing")
        elif ultralytics is None:
            self.log_fail("Cannot validate model because ultralytics is not installed")
        else:
            try:
                model = ultralytics.YOLO(str(deployed_model_file))
                self.log_pass("Model loaded successfully via ultralytics.YOLO")
                
                # Retrieve names
                if hasattr(model, 'names') and isinstance(model.names, dict):
                    model_names = set(model.names.values())
                elif hasattr(model, 'names') and isinstance(model.names, list):
                    model_names = set(model.names)
                elif hasattr(model.model, 'names'):
                    if isinstance(model.model.names, dict):
                        model_names = set(model.model.names.values())
                    else:
                        model_names = set(model.model.names)
                else:
                    model_names = set()
                    
                print(f"  Model classes found: {model_names}")
                
                if model_names == EXPECTED_CLASSES:
                    self.log_pass("Model classes match expected set exactly")
                else:
                    self.log_fail(f"Model classes mismatch! Expected {EXPECTED_CLASSES}, got {model_names}")
                    
            except Exception as e:
                self.log_fail(f"Failed to load model: {str(e)}")

        # 5. Environment Config
        self.print_section("5. Environment Configuration Check")
        def check_env(key):
            val = os.environ.get(key)
            print(f"  {key}: {val if val is not None else 'NOT SET'}")
            return val

        model_val = check_env("CRACK_MODEL_PATH")
        sim_val = check_env("DCS_ALLOW_SIMULATION")
        dist_val = check_env("ROVER_DISTANCE_MM")
        focal_val = check_env("ROVER_FOCAL_LENGTH_PX")
        
        if sim_val and sim_val.lower() == "true":
            self.log_warn("DCS_ALLOW_SIMULATION is set to 'true'. This should never be true for a real demo/deployment.")
        else:
            self.log_pass("DCS_ALLOW_SIMULATION is safely disabled or not 'true'")

        if dist_val is None or focal_val is None:
            self.log_warn("ROVER_DISTANCE_MM or ROVER_FOCAL_LENGTH_PX are unset (calibration is running on fallback defaults)")
        else:
            self.log_pass("Calibration constants are set")

        # 6. Live Inference Smoke Test
        self.print_section("6. Live Inference Smoke Test")
        if args.test_image:
            test_img_path = Path(args.test_image)
            print(f"  Running inference on {test_img_path}...")
            if not test_img_path.exists():
                self.log_fail(f"Test image not found at {test_img_path}")
            else:
                try:
                    # Add base_dir to sys.path to allow importing inference
                    sys.path.insert(0, str(base_dir))
                    from inference import run_inference
                    
                    result = run_inference(str(test_img_path))
                    defects = result.get("defects", [])
                    is_simulated = result.get("simulated", False)
                    
                    print(f"  Simulated Mode: {is_simulated}")
                    print(f"  Defects Found: {len(defects)}")
                    for d in defects:
                        print(f"    - {d.get('label')} ({d.get('confidence_pct')}%)")
                        
                    if is_simulated:
                        self.log_fail("Inference ran in SIMULATION MODE — do not use for demo")
                    else:
                        self.log_pass("Inference ran in LIVE mode successfully")
                        
                except Exception as e:
                    self.log_fail(f"Live inference smoke test failed: {e}")
        else:
            print("  No test image provided — skipping live inference smoke test")

        # 7. Final Summary
        self.print_section("FINAL SUMMARY")
        for check in self.checks:
            print(check)
            
        print("\n" + "="*50)
        if len(self.fails) == 0:
            print("✅ READY FOR DEMO")
        else:
            print("❌ NOT READY — fix FAIL items above first")
        print("="*50 + "\n")

if __name__ == "__main__":
    verifier = SetupVerifier()
    verifier.run_all()
