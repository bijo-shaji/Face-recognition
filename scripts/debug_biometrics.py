import face_recognition
import os
from PIL import Image, ImageOps
import numpy as np

img_path = "registered_faces/haritha___456744___MCA.jpg"

if os.path.exists(img_path):
    print(f"File exists at {img_path}")
    try:
        pil_img = Image.open(img_path)
        print(f"Original Mode: {pil_img.mode}")
        pil_img = ImageOps.exif_transpose(pil_img)
        pil_img = pil_img.convert("RGB")
        print(f"Post-Convert Mode: {pil_img.mode}")
        
        image_np = np.array(pil_img, dtype=np.uint8)
        print(f"Numpy Shape: {image_np.shape}, Dtype: {image_np.dtype}")
        
        encodings = face_recognition.face_encodings(image_np)
        if encodings:
            print(f"✅ Success! Detected {len(encodings)} face(s).")
        else:
            print("❌ Failed: No face detected in the file.")
    except Exception as e:
        print(f"❌ Exception: {e}")
else:
    print(f"❌ File not found at {img_path}")
