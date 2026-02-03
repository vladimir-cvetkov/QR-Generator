# 🧾 QR Code Generator with Logo & PDF Export

This Python script generates **QR codes with a centered logo** (including a clean white border for visibility) and exports them as **individual PNG/SVG files** and a **multi-page PDF sheet**.

---

## ⚙️ Features

- ✅ Generate QR codes from a list of URLs (CSV or TXT)
- ✅ Add a centered logo with a white border for a professional look
- ✅ Export both PNG and SVG formats for high-quality printing
- ✅ Automatically create a PDF sheet (3 per row) with each QR code and its URL below
- ✅ Clean, modular, and easy-to-customize Python script

---

## 📦 Installation

Clone the repository and install dependencies:

```bash
git clone https://github.com/your-username/qr-code-generator.git
cd qr-code-generator
python -m venv venv
# Activate the environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
pip install -r requirements.txt

▶️ Usage

1. Add your URLs to a purl_links.csv or purl_links.txt file (one URL per line).

2. Place your logo.png in the project folder.

3. Run the script: python qr_pdf.py
