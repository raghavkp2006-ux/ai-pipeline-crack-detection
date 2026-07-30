import torch

print(f"PyTorch version: {torch.__version__}")
is_available = torch.cuda.is_available()
print(f"CUDA is available: {is_available}")

if is_available:
    try:
        print(f"Device Name (0): {torch.cuda.get_device_name(0)}")
    except Exception as e:
        print(f"Could not get device name: {e}")
        
if hasattr(torch.version, 'cuda'):
    print(f"CUDA version PyTorch was built with: {torch.version.cuda}")
else:
    print("No CUDA version info found in torch.version")
