"""Single-thread OpenCV timings of the Chapter 18 operators on a 1280x720 8-bit grey frame (container x86 CPU).
Run: python3 -I book/tools/restructure/classic-cv/ext/experiments/timing.py"""
import time, platform
from pathlib import Path
import numpy as np, cv2
cv2.setNumThreads(1)
g = cv2.cvtColor(cv2.imread(str(Path(__file__).resolve().parents[1] / 'sources' / 'udacity_adv_test5.jpg')), cv2.COLOR_BGR2GRAY)
se = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1)); bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
clahe = cv2.createCLAHE(2.0, (8, 8)); k5 = np.ones((5, 5), np.float32) / 25
ops = {
 'box 5x5 (boxFilter)': lambda: cv2.boxFilter(g, -1, (5, 5)),
 'Gaussian 5x5': lambda: cv2.GaussianBlur(g, (5, 5), 1.2),
 'Gaussian 31x31 (sigma 5)': lambda: cv2.GaussianBlur(g, (31, 31), 5),
 'generic filter2D 5x5 (float kernel)': lambda: cv2.filter2D(g, -1, k5),
 'median 5x5': lambda: cv2.medianBlur(g, 5),
 'bilateral d=9': lambda: cv2.bilateralFilter(g, 9, 40, 3),
 'Sobel x+y (16-bit)': lambda: (cv2.Sobel(g, cv2.CV_16S, 1, 0), cv2.Sobel(g, cv2.CV_16S, 0, 1)),
 'Canny 50/150': lambda: cv2.Canny(g, 50, 150),
 'Otsu threshold': lambda: cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU),
 'adaptive mean 51x51': lambda: cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 51, -25),
 'top-hat 25x1': lambda: cv2.morphologyEx(g, cv2.MORPH_TOPHAT, se),
 'erode 3x3': lambda: cv2.erode(bw, None),
 'connected components + stats': lambda: cv2.connectedComponentsWithStats(bw, connectivity=8),
 'histogram (calcHist)': lambda: cv2.calcHist([g], [0], None, [256], [0, 256]),
 'equalizeHist': lambda: cv2.equalizeHist(g),
 'CLAHE 8x8 clip 2': lambda: clahe.apply(g),
 'pyrDown': lambda: cv2.pyrDown(g),
 'integral image': lambda: cv2.integral(g),
}
print('CPU:', platform.processor() or platform.machine(), '| OpenCV', cv2.__version__, '| 1 thread, 1280x720 u8, median of 50 runs')
for n, f in ops.items():
    f(); ts = []
    for _ in range(50):
        t = time.perf_counter(); f(); ts.append(time.perf_counter() - t)
    print(f'  {n:38s} {1000 * np.median(ts):7.3f} ms')
