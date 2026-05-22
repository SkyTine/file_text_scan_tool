import easyocr
import cv2
import numpy as np

# 中文 + 英文
reader = easyocr.Reader(['ch_sim', 'en'])

# 你的图片
img_path = r"C:\Users\super\Desktop\测试文件夹\89c43246-c14e-4a2f-a118-7b5bceb8e3ff.png"

img = cv2.imdecode(np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR)

# 识别
results = reader.readtext(img, detail=0, paragraph=True)



# 输出
print("===== 识别结果 =====")
for text in results:
    print(text)