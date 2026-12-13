"""
dac_trung.py - dac trung khuon mat dung chung cho train_svm.py va nhan_dien.py.
  - trich_vector(): YuNet + SFace -> vector danh tinh 128 chieu (dung cho SVM, MOI)
  - HOG / tang_cuong / doc_anh: giu lai tu ban cu (khong con dung trong train_svm.py)
"""
import os
import shutil
import tempfile
import cv2
import numpy as np

KICH_THUOC_HOG = 128

# HOG: cua so 128x128, block 16x16, buoc 8, cell 8, 9 huong -> 8100 dac trung
_hog = cv2.HOGDescriptor((KICH_THUOC_HOG, KICH_THUOC_HOG), (16, 16), (8, 8), (8, 8), 9)

def tien_xu_ly(mat_bgr, kich_thuoc=KICH_THUOC_HOG):
    """Anh mat BGR -> xam, resize, CLAHE (can bang sang). Dung chung luc train va nhan dien."""
    xam = cv2.cvtColor(mat_bgr, cv2.COLOR_BGR2GRAY)
    xam = cv2.resize(xam, (kich_thuoc, kich_thuoc))
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(xam)

def trich_hog(mat_bgr):
    """Anh mat BGR (da cat) -> vector HOG."""
    return _hog.compute(tien_xu_ly(mat_bgr)).flatten()

def doc_anh(duong_dan):
    """Doc anh an toan voi duong dan co dau tieng Viet."""
    data = np.fromfile(duong_dan, dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

def tang_cuong(mat_bgr, rng, so_bien_the=3):
    """Tra ve anh goc + anh lat guong + vai bien the (xoay nhe, doi sang). Chi dung khi train."""
    kq = [mat_bgr, cv2.flip(mat_bgr, 1)]
    h, w = mat_bgr.shape[:2]
    for _ in range(so_bien_the):
        goc = rng.uniform(-8, 8)
        alpha = rng.uniform(0.75, 1.25)   # do tuong phan
        beta = rng.uniform(-20, 20)       # do sang
        M = cv2.getRotationMatrix2D((w / 2, h / 2), goc, 1.0)
        x = cv2.warpAffine(mat_bgr, M, (w, h), borderMode=cv2.BORDER_REFLECT)
        x = cv2.convertScaleAbs(x, alpha=alpha, beta=beta)
        kq.append(x)
    return kq


# ====================== SFace: YuNet cat mat + SFace vector 128 chieu ======================
_GOC = os.path.dirname(os.path.abspath(__file__))
YUNET_FILE = os.path.join(_GOC, "face_detection_yunet_2023mar.onnx")
SFACE_FILE = os.path.join(_GOC, "face_recognition_sface_2021dec.onnx")
_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models/"
YUNET_URL = _ZOO + "face_detection_yunet/face_detection_yunet_2023mar.onnx"
SFACE_URL = _ZOO + "face_recognition_sface/face_recognition_sface_2021dec.onnx"

_yunet_cat = None
_sface = None


def _dam_bao_file(duong_dan, url, toi_thieu):
    """Co file va du lon thi thoi, khong thi tai ve (YuNet ~230KB, SFace ~37MB)."""
    if os.path.exists(duong_dan) and os.path.getsize(duong_dan) > toi_thieu:
        return
    import urllib.request
    ten = os.path.basename(duong_dan)
    print(f"Dang tai {ten} ...")
    try:
        urllib.request.urlretrieve(url, duong_dan)
        if os.path.getsize(duong_dan) > toi_thieu:
            print("Da tai xong:", ten)
            return
    except Exception as e:
        print("Khong tai duoc:", e)
    if os.path.exists(duong_dan):
        os.remove(duong_dan)
    raise FileNotFoundError(f"Thieu {ten}. Tai tay tu:\n  {url}\nroi dat canh dac_trung.py")


def _duong_dan_an_toan(duong_dan):
    """OpenCV tren Windows khong doc duoc duong dan co dau -> chep sang thu muc tam khong dau."""
    try:
        duong_dan.encode("ascii")
        return duong_dan
    except UnicodeEncodeError:
        pass
    thu_muc = tempfile.gettempdir()
    try:
        thu_muc.encode("ascii")
    except UnicodeEncodeError:
        thu_muc = "C:\\" if os.name == "nt" else "/tmp"
    dich = os.path.join(thu_muc, os.path.basename(duong_dan))
    if not os.path.exists(dich) or os.path.getsize(dich) != os.path.getsize(duong_dan):
        shutil.copyfile(duong_dan, dich)
    return dich


def nap_sface():
    """Nap (1 lan) bo do mat YuNet dung cho anh da cat + bo nhan dang SFace."""
    global _yunet_cat, _sface
    if _sface is None:
        _dam_bao_file(YUNET_FILE, YUNET_URL, 100_000)
        _dam_bao_file(SFACE_FILE, SFACE_URL, 30_000_000)
        _yunet_cat = cv2.FaceDetectorYN.create(
            _duong_dan_an_toan(YUNET_FILE), "", (320, 320), 0.6, 0.3, 5000)
        _sface = cv2.FaceRecognizerSF.create(_duong_dan_an_toan(SFACE_FILE), "")
    return _yunet_cat, _sface


def trich_vector(mat_bgr, le=60):
    """Anh mat BGR (da cat, vd 160x160) -> vector SFace 128 chieu da chuan hoa L2, hoac None neu khong thay mat.
    DUNG CHUNG luc train va luc nhan dien nen hai ben luon khop nhau."""
    det, rec = nap_sface()
    anh = mat_bgr
    if min(anh.shape[:2]) < 300:   # anh da cat sat mat -> them vien de YuNet do duoc
        anh = cv2.copyMakeBorder(anh, le, le, le, le, cv2.BORDER_REPLICATE)
    det.setInputSize((anh.shape[1], anh.shape[0]))
    _, faces = det.detect(anh)
    if faces is None or len(faces) == 0:
        return None
    mat = max(faces, key=lambda f: f[2] * f[3])
    try:
        vec = rec.feature(rec.alignCrop(anh, mat)).flatten().astype(np.float32)
    except cv2.error:
        return None
    chuan = float(np.linalg.norm(vec))
    return vec / chuan if chuan > 0 else None