"""
khuon_mat.py - module dung chung cho chup du lieu, train SVM+HOG va nhan dien.
Gom: lay anh tu ESP32, do mat, cat khung mat, tien xu ly cho HOG.
"""
import os
import time
import hashlib
import threading
import http.client
import cv2
import numpy as np

# ------------------------- Cau hinh -------------------------
IP_CAM = os.environ.get("ESP32_HOST", "")
KICH_THUOC_LUU = 160    # anh mat mau luu ra dataset (BGR)
KICH_THUOC_HOG = 128     # kich thuoc dua vao HOG (xam)

# ------------------------- Camera -------------------------
class Camera:
    """Doc /capture o luong rieng, luon giu khung hinh moi nhat.
    ESP32 hay tra ve CUNG 1 khung nhieu lan -> chi tang so_khung khi la khung that su moi
    (dung header X-Frame-Seq neu firmware co gui, khong thi so sanh noi dung)."""
    def __init__(self, ip=IP_CAM, nghi=0.15):
        self.ip = ip
        self.nghi = nghi
        self.frame = None
        self.lock = threading.Lock()
        self.chay = True
        self.loi = 0
        self.so_khung = 0       # tang 1 moi khi co khung moi
        self._khoa_cu = None
        threading.Thread(target=self._lap, daemon=True).start()

    def _lap(self):
        conn = None
        while self.chay:
            try:
                if conn is None:
                    conn = http.client.HTTPConnection(self.ip, 80, timeout=5)
                conn.request("GET", "/capture")
                response = conn.getresponse()
                data = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status} {response.reason}")
                khoa = response.getheader("X-Frame-Seq") or hashlib.md5(data).hexdigest()
                if khoa != self._khoa_cu:
                    f = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
                    if f is None:
                        raise RuntimeError("ESP32 trả về dữ liệu không phải ảnh JPEG hợp lệ")
                    with self.lock:
                        self.frame = f
                        self.so_khung += 1
                    self._khoa_cu = khoa
                if self.loi:
                    print(f"Đã kết nối camera tại http://{self.ip}/capture")
                self.loi = 0
            except Exception as e:
                self.loi += 1
                if self.loi in (1, 10, 50):
                    print(
                        f"Không lấy được ảnh từ http://{self.ip}/capture "
                        f"(lần {self.loi}): {type(e).__name__}: {e}. Đang thử lại..."
                    )
                try:
                    conn.close()
                except Exception:
                    pass
                conn = None
                time.sleep(0.5)
            time.sleep(self.nghi)

    def lay(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def dung(self):
        self.chay = False

# ------------------------- Do mat -------------------------
YUNET_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "face_detection_yunet_2023mar.onnx")
YUNET_URL = ("https://github.com/opencv/opencv_zoo/raw/main/models/"
             "face_detection_yunet/face_detection_yunet_2023mar.onnx")

def _tai_yunet():
    """Tai model YuNet (~230KB) neu chua co. Thanh cong tra ve True."""
    if os.path.exists(YUNET_FILE) and os.path.getsize(YUNET_FILE) > 100_000:
        return True
    try:
        import urllib.request
        print("Dang tai model YuNet...")
        urllib.request.urlretrieve(YUNET_URL, YUNET_FILE)
        if os.path.getsize(YUNET_FILE) > 100_000:
            print("Da tai xong:", YUNET_FILE)
            return True
        os.remove(YUNET_FILE)
    except Exception as e:
        print("Khong tai duoc YuNet:", e)
    print("-> Tai tay file nay roi dat canh khuon_mat.py:\n  ", YUNET_URL)
    return False

def _khoi_tao_yunet():
    """OpenCV tren Windows khong doc duoc duong dan co dau -> chep sang thu muc tam khong dau."""
    try:
        return cv2.FaceDetectorYN.create(YUNET_FILE, "", (640, 480), 0.7, 0.3, 5000)
    except Exception as e:
        print("Doc model tu duong dan goc that bai, thu duong dan khong dau...")
    import shutil
    import tempfile
    thu_muc = tempfile.gettempdir()
    try:
        thu_muc.encode("ascii")
    except UnicodeEncodeError:
        thu_muc = "C:\\" if os.name == "nt" else "/tmp"
    dich = os.path.join(thu_muc, "yunet_2023mar.onnx")
    shutil.copyfile(YUNET_FILE, dich)
    return cv2.FaceDetectorYN.create(dich, "", (640, 480), 0.7, 0.3, 5000)

_yunet = None
if _tai_yunet():
    try:
        _yunet = _khoi_tao_yunet()
        print("Dang dung bo do mat YuNet (chiu nghieng mat tot)")
    except Exception as e:
        print("Khong khoi tao duoc YuNet:", e)
if _yunet is None:
    print("Dang dung bo do mat Haar nhieu goc (kem hon YuNet)")

_haar_thang = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
_haar_nghieng = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")

def _iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x1, y1 = max(ax, bx), max(ay, by)
    x2, y2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    giao = max(0, x2 - x1) * max(0, y2 - y1)
    hop = aw * ah + bw * bh - giao
    return giao / hop if hop > 0 else 0

def _loc_trung(ds):
    """Bo cac khung trung nhau, giu khung lon hon."""
    ds = sorted(ds, key=lambda b: b[2] * b[3], reverse=True)
    giu = []
    for b in ds:
        if all(_iou(b, k) < 0.3 for k in giu):
            giu.append(b)
    return giu

def _tim_yunet(frame):
    h, w = frame.shape[:2]
    _yunet.setInputSize((w, h))
    _, faces = _yunet.detect(frame)
    ds = []
    if faces is not None:
        for f in faces:
            x, y, bw, bh = [int(v) for v in f[:4]]
            x, y = max(0, x), max(0, y)
            bw, bh = min(bw, w - x), min(bh, h - y)
            if bw > 40 and bh > 40:
                ds.append((x, y, bw, bh))
    return ds

def _tim_haar(frame, ti_le=0.5):
    """Haar: thang, nghieng dau (xoay +-20 do), va quay ngang trai/phai."""
    xam = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    nho = cv2.equalizeHist(cv2.resize(xam, None, fx=ti_le, fy=ti_le))
    h, w = nho.shape
    toi_thieu = (int(120 * ti_le), int(120 * ti_le))
    kq = []

    # 1) mat thang va nghieng dau (xoay anh roi do)
    for goc in (0, 20, -20):
        if goc == 0:
            anh = nho
            M_nguoc = None
        else:
            M = cv2.getRotationMatrix2D((w / 2, h / 2), goc, 1.0)
            anh = cv2.warpAffine(nho, M, (w, h))
            M_nguoc = cv2.invertAffineTransform(M)
        for (x, y, bw, bh) in _haar_thang.detectMultiScale(
                anh, 1.1, 5, minSize=toi_thieu):
            cx, cy = x + bw / 2, y + bh / 2
            if M_nguoc is not None:
                cx, cy = M_nguoc @ np.array([cx, cy, 1.0])
            kq.append((int(cx - bw / 2), int(cy - bh / 2), int(bw), int(bh)))

    # 2) mat quay ngang (phai) va anh lat guong (trai)
    for (x, y, bw, bh) in _haar_nghieng.detectMultiScale(nho, 1.1, 4, minSize=toi_thieu):
        kq.append((x, y, bw, bh))
    lat = cv2.flip(nho, 1)
    for (x, y, bw, bh) in _haar_nghieng.detectMultiScale(lat, 1.1, 4, minSize=toi_thieu):
        kq.append((w - x - bw, y, bw, bh))

    kq = _loc_trung(kq)
    return [(max(0, int(x / ti_le)), max(0, int(y / ti_le)),
             int(bw / ti_le), int(bh / ti_le)) for (x, y, bw, bh) in kq]

def tim_mat(frame):
    """Tra ve danh sach (x, y, w, h) tren anh goc."""
    if _yunet is not None:
        return _tim_yunet(frame)
    return _tim_haar(frame)

def mat_lon_nhat(ds):
    return max(ds, key=lambda b: b[2] * b[3]) if len(ds) else None

# ------------------------- Cat khung mat -------------------------
def cat_mat(frame, box, le=0.15, kich_thuoc=KICH_THUOC_LUU):
    """Cat vuong quanh mat (them le), resize ve kich_thuoc x kich_thuoc (BGR)."""
    x, y, w, h = box
    cx, cy = x + w // 2, y + h // 2
    canh = int(max(w, h) * (1 + 2 * le))
    x1, y1 = max(0, cx - canh // 2), max(0, cy - canh // 2)
    x2, y2 = min(frame.shape[1], x1 + canh), min(frame.shape[0], y1 + canh)
    mat = frame[y1:y2, x1:x2]
    return cv2.resize(mat, (kich_thuoc, kich_thuoc))

from dac_trung import tien_xu_ly  # noqa: E402  (mot noi duy nhat dinh nghia tien xu ly)

# ------------------------- Doc / ghi anh (duong dan co dau) -------------------------
def luu_anh(duong_dan, anh):
    os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
    ok, buf = cv2.imencode(".jpg", anh)
    if ok:
        buf.tofile(duong_dan)

def doc_anh(duong_dan):
    data = np.fromfile(duong_dan, dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)
