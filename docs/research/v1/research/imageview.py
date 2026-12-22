"""Use original scans only when their root is explicitly supplied."""
from pathlib import Path
import hashlib,os,cv2,numpy as np
def grayscale(root,e,d):
 orig=os.environ.get('KX_ORIGINAL')
 if not orig:return cv2.imread(str(root/e['image']),cv2.IMREAD_GRAYSCALE)
 path=Path(orig)/d['source']['source_image_path']
 b=path.read_bytes()
 if hashlib.sha256(b).hexdigest()!=e['sha256']:raise ValueError(path)
 img=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_GRAYSCALE)
 if img.shape!=(e['height'],e['width']):raise ValueError(path)
 return img
