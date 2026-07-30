import urllib.request
import json
import os

sample_image = "sample.jpg"

if not os.path.exists(sample_image):
    print(f"Error: Please provide a '{sample_image}' file in the backend directory to test the API.")
    exit(1)

boundary = "boundary123"

with open(sample_image, "rb") as f:
    file_bytes = f.read()

body = (
    f"--{boundary}\r\n"
    f"Content-Disposition: form-data; name=\"file\"; filename=\"{sample_image}\"\r\n"
    f"Content-Type: image/jpeg\r\n\r\n".encode('utf-8') + 
    file_bytes + 
    f"\r\n--{boundary}--\r\n".encode('utf-8')
)

req = urllib.request.Request("http://127.0.0.1:8080/predict", method="POST")
req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

try:
    with urllib.request.urlopen(req, data=body) as res:
        response_data = json.loads(res.read())
        print(json.dumps(response_data, indent=2))
except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e}")
    print(e.read().decode())
except Exception as e:
    print(f"Error: {e}")
