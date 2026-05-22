# SkyTineSensitiveScanner

一个本地敏感词扫描桌面工具，用于批量扫描文件夹中的 PDF、Word 文档和图片文件，识别其中是否包含指定敏感词。

## 功能

- 支持扫描文件夹及其子目录。
- 支持 PDF、DOCX、DOC 文档。
- 支持 JPG、JPEG、PNG、BMP、TIFF 图片。
- 图片内容通过 EasyOCR 识别，支持中文简体和英文。
- 可在界面中自定义敏感词列表。
- 扫描结果以表格展示文件路径和匹配到的词。

## 环境要求

- Python 3.10 或更新版本
- Windows 环境优先
- 已安装项目依赖

主要依赖包括：

- PySide6
- EasyOCR
- PyMuPDF
- python-docx
- opencv-python
- numpy

完整依赖见 [requirements.txt](requirements.txt)。

## 安装

建议使用虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

如果 PowerShell 阻止激活脚本运行，可以先调整当前用户的执行策略：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 运行

```powershell
python main.py
```

启动后：

1. 在输入框中填写敏感词，使用英文逗号分隔。
2. 点击选择文件夹并扫描。
3. 等待进度条完成。
4. 在结果表格中查看命中的文件和敏感词。

## OCR 模型

程序使用 EasyOCR 的中文简体和英文模型：

```python
easyocr.Reader(['ch_sim', 'en'])
```

打包版本会从项目目录下的 `.EasyOCR/model` 读取模型文件，并通过 PyInstaller spec 文件一起打包。

本地开发时，如果模型不存在，EasyOCR 通常会在首次运行时下载模型。该目录体积较大，已在 `.gitignore` 中排除，不建议提交到 Git 仓库。

## 打包

项目包含 PyInstaller 配置文件 [SkyTineSensitiveScanner.spec](SkyTineSensitiveScanner.spec)。

安装 PyInstaller 后可执行：

```powershell
pyinstaller SkyTineSensitiveScanner.spec
```

打包结果默认生成在 `dist/` 目录，构建缓存生成在 `build/` 目录。这两个目录已被 `.gitignore` 排除。

## Git 说明

当前仓库会跟踪源码、依赖清单、打包配置和文档。

以下内容不会提交：

- 虚拟环境：`.venv/`、`.venvpkg/`
- IDE 配置：`.idea/`、`.vscode/`
- EasyOCR 模型缓存：`.EasyOCR/`
- 构建产物：`build/`、`dist/`
- Python 缓存和测试缓存

## 注意事项

- `.doc` 文件读取依赖 `textract`，但当前 [requirements.txt](requirements.txt) 中未列出该依赖。如果需要稳定支持 `.doc`，后续应补充并验证相关依赖。
- OCR 扫描图片和扫描版 PDF 可能较慢，速度取决于 CPU/GPU、文件数量和图片大小。
- 当前扫描逻辑会移除换行和空格后进行简单字符串匹配，适合关键词命中检查，不包含复杂语义分析。
