import urllib.request
import json

boundary = "boundary123"
body = (
    f"--{boundary}\r\n"
    f"Content-Disposition: form-data; name=\"file\"; filename=\"test.jpg\"\r\n"
    f"Content-Type: image/jpeg\r\n\r\n"
    f"fakebytes\r\n"
    f"--{boundary}--\r\n"
)

req = urllib.request.Request("http://127.0.0.1:8080/predict", method="POST")
req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

try:
    with urllib.request.urlopen(req, data=body.encode('utf-8')) as res:
        response_data = json.loads(res.read())
        print(json.dumps(response_data, indent=2))
except Exception as e:
    print(f"Error: {e}")
