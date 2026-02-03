# QR Code Generator

## Overview
A web-based QR code generator with a user-friendly UI built using Streamlit. Generates customizable QR codes - single or batch from CSV - with optional logo embedding. Allows downloading as PNG or PDF.

## Features
- **Single QR Mode**: Generate individual QR codes from URL or text
- **Batch CSV Mode**: Upload CSV with name, last_name, number, url columns to generate multiple QR codes
- Upload and embed logos in the center of QR codes
- Customizable QR size, border, and colors
- Adjustable error correction levels (L, M, Q, H)
- Auto-scaling of logos with white border for visibility
- Download options:
  - Single: PNG file
  - Batch: PDF sheet with user info, or ZIP of all PNGs

## Project Structure
- `app.py` - Main Streamlit web application with single and batch QR generation
- `qr_pdf.py` - Original CLI script for batch QR generation from CSV to PDF
- `requirements.txt` - Python dependencies

## Running the App
The Streamlit app runs on port 5000:
```bash
streamlit run app.py --server.port 5000 --server.address 0.0.0.0 --server.headless true
```

## CSV Format for Batch Processing
```csv
name,last_name,number,url
John,Doe,001,https://example.com/john
Jane,Smith,002,https://example.com/jane
```

Required column: `url` (or `urls`, `link`, `links`)
Optional columns: `name`, `last_name`, `number`

## Dependencies
- streamlit - Web UI framework
- qrcode[pil] - QR code generation
- pillow - Image processing
- reportlab - PDF generation
- svglib - SVG support

## Recent Changes
- 2025-12-16: Added batch CSV processing with PDF and ZIP download
- 2025-12-16: Upgraded to Streamlit web UI with full configuration options
- Added logo embedding with auto-scaling and white border
- Added color pickers for foreground/background
- Added error correction level selector
- Added download functionality
