import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
import docx
import easyocr
import fitz  # PyMuPDF
import numpy as np
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog,
    QTableWidget, QTableWidgetItem, QLabel, QProgressBar, QLineEdit, QHeaderView
)

# 支持文件类型
TEXT_EXT = ['.pdf', '.docx', '.doc']
IMAGE_EXT = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']

####ocr配置：
# 获取项目根目录
base_path = getattr(sys, '_MEIPASS', os.path.abspath("."))
# 指定模型目录为项目根路径下的 .EasyOCR\model
model_path = os.path.join(base_path, ".EasyOCR", "model")
# 中文 + 英文 OCR
reader = easyocr.Reader(['ch_sim', 'en'], model_storage_directory=model_path)
####


# ---------------- 文件扫描逻辑 ----------------
def extract_text_from_pdf(file_path):
    text = ""
    try:
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text("text")
    except Exception as e:
        print(f"PDF读取失败: {file_path} -> {e}")
    return text


def extract_text_from_docx_or_doc(file_path):
    text = ""
    ext = file_path.suffix.lower()
    try:
        if ext == ".docx":
            doc = docx.Document(file_path)
            text = "".join([p.text for p in doc.paragraphs])
        else:  # .doc
            import textract
            text = textract.process(str(file_path)).decode('utf-8')
    except Exception as e:
        print(f"Word读取失败: {file_path} -> {e}")
    return text


def extract_text_from_image(file_path):
    text = ""
    try:
        # 使用 np.fromfile + cv2.imdecode 读取带中文路径的图片
        img = cv2.imdecode(np.fromfile(str(file_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            print(f"图片读取失败: {file_path}")
            return ""
        # OCR 识别
        text = reader.readtext(img, detail=0, paragraph=True)
        text = "".join(text)
    except Exception as e:
        print(f"OCR失败: {file_path} -> {e}")
    return text


def scan_file(file_path, sensitive_words):
    ext = file_path.suffix.lower()
    text = ""
    if ext == ".pdf":
        text = extract_text_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        text = extract_text_from_docx_or_doc(file_path)
    elif ext in IMAGE_EXT:
        text = extract_text_from_image(file_path)
    else:
        return None

    text = text.replace("\n", "").replace(" ", "")
    found_words = [w for w in sensitive_words if w in text]
    if found_words:
        return {"file": str(file_path), "words": found_words}
    return None


def scan_directory(directory, sensitive_words, progress_callback=None):
    results = []
    files = []
    for root, _, fs in os.walk(directory):
        for f in fs:
            file_path = Path(root) / f
            if file_path.suffix.lower() in TEXT_EXT + IMAGE_EXT:
                files.append(file_path)

    total = len(files)
    with ThreadPoolExecutor(max_workers=4) as executor:
        future_to_file = {executor.submit(scan_file, f, sensitive_words): f for f in files}
        for i, future in enumerate(as_completed(future_to_file)):
            res = future.result()
            if res:
                results.append(res)
            if progress_callback:
                progress_callback(i + 1, total)
    return results


# ---------------- GUI 界面 ----------------
class SensitiveScanApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SkyTineSensitiveScanner")
        self.resize(1000, 600)

        layout = QVBoxLayout()
        self.setLayout(layout)

        # 已扫描文件集合，去重用
        self.scanned_files = set()

        # 显示支持的文件类型
        supported_types = TEXT_EXT + IMAGE_EXT
        self.support_label = QLabel(f"支持扫描的文件类型: {', '.join(supported_types)}")
        layout.addWidget(self.support_label)

        # 敏感词输入
        word_layout = QHBoxLayout()
        layout.addLayout(word_layout)
        self.word_label = QLabel("敏感词列表 (逗号分隔)：")
        word_layout.addWidget(self.word_label)
        self.word_input = QLineEdit("秘密,机密,绝密")
        word_layout.addWidget(self.word_input)

        # 扫描按钮
        self.select_btn = QPushButton("选择文件夹并扫描")
        self.select_btn.clicked.connect(self.select_folder)
        layout.addWidget(self.select_btn)

        # 进度条
        self.progress = QProgressBar()
        layout.addWidget(self.progress)

        # 扫描结果表格
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["文件路径", "匹配词"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        layout.addWidget(self.table)

        # 状态标签
        self.label = QLabel("等待扫描...")
        layout.addWidget(self.label)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if folder:
            words_text = self.word_input.text().strip()
            sensitive_words = [w.strip() for w in words_text.split(",") if w.strip()]
            if not sensitive_words:
                self.label.setText("敏感词列表为空，请输入至少一个词")
                return

            self.label.setText(f"扫描中: {folder}")
            QApplication.processEvents()
            results = scan_directory(folder, sensitive_words, progress_callback=self.update_progress)
            self.progress.setValue(100)
            self.show_results(results)

    def update_progress(self, current, total):
        self.progress.setMaximum(total)
        self.progress.setValue(current)
        QApplication.processEvents()

    def show_results(self, results):
        # 去掉重复文件
        new_rows = []
        for r in results:
            if r["file"] not in self.scanned_files:
                self.scanned_files.add(r["file"])
                new_rows.append(r)

        start_row = self.table.rowCount()
        self.table.setRowCount(start_row + len(new_rows))
        for i, r in enumerate(new_rows):
            self.table.setItem(start_row + i, 0, QTableWidgetItem(r["file"]))
            self.table.setItem(start_row + i, 1, QTableWidgetItem(", ".join(r["words"])))

        self.label.setText(f"扫描完成，共发现 {len(new_rows)} 个新文件包含敏感词")


# ---------------- 运行 ----------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SensitiveScanApp()
    window.show()
    sys.exit(app.exec())
