
# Recorte clássico (OpenCV GrabCut, sem IA generativa) de fotos REAIS do anúncio.
import cv2, numpy as np, sys
src, out, rect = sys.argv[1], sys.argv[2], tuple(int(v) for v in sys.argv[3].split(','))
img = cv2.imread(src)
mask = np.zeros(img.shape[:2], np.uint8)
bgd = np.zeros((1,65), np.float64); fgd = np.zeros((1,65), np.float64)
cv2.grabCut(img, mask, rect, bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
# reforço: verde escuro do aparelho = frente certa
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
green = cv2.inRange(hsv, (55, 60, 15), (95, 255, 170))
green = cv2.erode(green, np.ones((5,5),np.uint8))
mask[green>0] = cv2.GC_FGD
cv2.grabCut(img, mask, None, bgd, fgd, 5, cv2.GC_INIT_WITH_MASK)
m = np.where((mask==1)|(mask==3), 255, 0).astype(np.uint8)
n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
if n > 1:
    big = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]); m = np.where(lab==big, 255, 0).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9,9),np.uint8))
# preencher buracos
ff = m.copy(); h,w = m.shape; fm = np.zeros((h+2,w+2),np.uint8); cv2.floodFill(ff, fm, (0,0), 255); m = m | cv2.bitwise_not(ff)
m = cv2.GaussianBlur(m, (5,5), 0)
x,y,ww,hh = cv2.boundingRect((m>10).astype(np.uint8))
rgba = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA); rgba[:,:,3] = m
cv2.imwrite(out, rgba[y:y+hh, x:x+ww])
print(out, ww, hh)
