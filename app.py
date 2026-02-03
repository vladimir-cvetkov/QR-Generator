import streamlit as st
import qrcode
from PIL import Image
import io
import csv
import zipfile
from typing import Tuple, List, Dict
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from textwrap import wrap

st.set_page_config(
    page_title="QR Code Generator",
    page_icon="🔲",
    layout="centered"
)

ERROR_CORRECTION_LEVELS = {
    "L (Low - 7%)": qrcode.constants.ERROR_CORRECT_L,
    "M (Medium - 15%)": qrcode.constants.ERROR_CORRECT_M,
    "Q (Quartile - 25%)": qrcode.constants.ERROR_CORRECT_Q,
    "H (High - 30%)": qrcode.constants.ERROR_CORRECT_H
}


def validate_inputs(qr_content: str, logo_file, enable_logo: bool) -> Tuple[bool, str]:
    if not qr_content or not qr_content.strip():
        return False, "Please enter URL or text content for the QR code."
    
    if enable_logo and logo_file is None:
        return False, "Please upload a logo image or disable logo embedding."
    
    return True, ""


def add_logo_to_qr(qr_image: Image.Image, logo_image: Image.Image, logo_size_percent: int = 20) -> Image.Image:
    logo = logo_image.copy()
    
    if logo.mode == "RGBA":
        logo = logo.convert("RGBA")
    else:
        logo = logo.convert("RGB")
    
    qr_width, qr_height = qr_image.size
    logo_max_size = int(qr_width * logo_size_percent / 100)
    
    logo_w, logo_h = logo.size
    scale = min(logo_max_size / logo_w, logo_max_size / logo_h)
    new_logo_size = (int(logo_w * scale), int(logo_h * scale))
    logo = logo.resize(new_logo_size, Image.Resampling.LANCZOS)
    
    border_size = max(4, int(new_logo_size[0] * 0.1))
    bordered_size = (new_logo_size[0] + 2 * border_size, new_logo_size[1] + 2 * border_size)
    bordered_logo = Image.new("RGB", bordered_size, "white")
    
    paste_pos = (border_size, border_size)
    if logo.mode == "RGBA":
        bordered_logo.paste(logo, paste_pos, mask=logo)
    else:
        bordered_logo.paste(logo, paste_pos)
    
    pos_x = (qr_width - bordered_size[0]) // 2
    pos_y = (qr_height - bordered_size[1]) // 2
    
    qr_image.paste(bordered_logo, (pos_x, pos_y))
    
    return qr_image


def generate_qr(
    content: str,
    qr_size: int = 10,
    border_size: int = 4,
    error_correction: int = qrcode.constants.ERROR_CORRECT_M,
    fg_color: str = "#000000",
    bg_color: str = "#FFFFFF",
    logo_image: Image.Image = None,
    enable_logo: bool = False,
    logo_size_percent: int = 20
) -> Image.Image:
    
    if enable_logo and logo_image is not None:
        error_correction = qrcode.constants.ERROR_CORRECT_H
    
    qr = qrcode.QRCode(
        version=None,
        error_correction=error_correction,
        box_size=qr_size,
        border=border_size,
    )
    qr.add_data(content)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color=fg_color, back_color=bg_color).convert("RGB")
    
    if enable_logo and logo_image is not None:
        img = add_logo_to_qr(img, logo_image, logo_size_percent)
    
    return img


def image_to_bytes(img: Image.Image) -> bytes:
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.getvalue()


def parse_csv(csv_file) -> Tuple[List[Dict], str]:
    try:
        content = csv_file.read().decode("utf-8")
        csv_file.seek(0)
        
        reader = csv.DictReader(io.StringIO(content))
        fieldnames = reader.fieldnames
        
        if not fieldnames:
            return [], "CSV file appears to be empty or has no headers."
        
        required_fields = ["url"]
        fieldnames_lower = [f.lower().strip() for f in fieldnames]
        
        url_field = None
        for f in fieldnames:
            if f.lower().strip() in ["url", "urls", "link", "links"]:
                url_field = f
                break
        
        if not url_field:
            return [], "CSV must have a column named 'url', 'urls', 'link', or 'links'."
        
        name_field = None
        for f in fieldnames:
            if f.lower().strip() in ["name", "first_name", "firstname"]:
                name_field = f
                break
        
        lastname_field = None
        for f in fieldnames:
            if f.lower().strip() in ["last_name", "lastname", "surname"]:
                lastname_field = f
                break
        
        number_field = None
        for f in fieldnames:
            if f.lower().strip() in ["number", "id", "phone", "num"]:
                number_field = f
                break
        
        records = []
        for i, row in enumerate(reader):
            url = row.get(url_field, "").strip()
            if not url:
                continue
            
            record = {
                "row": i + 1,
                "name": row.get(name_field, "") if name_field else "",
                "last_name": row.get(lastname_field, "") if lastname_field else "",
                "number": row.get(number_field, "") if number_field else "",
                "url": url
            }
            records.append(record)
        
        if not records:
            return [], "No valid records found in CSV (all rows missing URLs)."
        
        return records, ""
    
    except Exception as e:
        return [], f"Error parsing CSV: {str(e)}"


def create_batch_pdf(qr_entries: List[Dict], include_info: bool = True) -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    x, y = 50, height - 200
    max_per_row = 3
    counter = 0
    
    for entry in qr_entries:
        img_buffer = io.BytesIO()
        entry["image"].save(img_buffer, format="PNG")
        img_buffer.seek(0)
        img_reader = ImageReader(img_buffer)
        
        c.drawImage(img_reader, x, y, width=150, height=150)
        
        if include_info:
            c.setFont("Helvetica-Bold", 9)
            info_y = y - 12
            
            full_name = f"{entry.get('name', '')} {entry.get('last_name', '')}".strip()
            if full_name:
                c.drawString(x, info_y, full_name[:25])
                info_y -= 10
            
            if entry.get("number"):
                c.setFont("Helvetica", 8)
                c.drawString(x, info_y, f"#{entry['number']}")
                info_y -= 10
            
            c.setFont("Helvetica", 7)
            wrapped_url = wrap(entry["url"], 28)
            for line in wrapped_url[:2]:
                c.drawString(x, info_y, line)
                info_y -= 8
        
        x += 170
        counter += 1
        
        if counter % max_per_row == 0:
            x = 50
            y -= 220
        
        if y < 200:
            c.showPage()
            x, y = 50, height - 200
    
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def create_batch_zip(qr_entries: List[Dict]) -> bytes:
    buffer = io.BytesIO()
    
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for entry in qr_entries:
            name_parts = []
            if entry.get("name"):
                name_parts.append(entry["name"])
            if entry.get("last_name"):
                name_parts.append(entry["last_name"])
            if entry.get("number"):
                name_parts.append(f"_{entry['number']}")
            
            if name_parts:
                filename = "_".join(name_parts)
            else:
                filename = f"qr_{entry['row']}"
            
            safe_filename = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
            safe_filename = f"{safe_filename}.png"
            
            img_bytes = image_to_bytes(entry["image"])
            zf.writestr(safe_filename, img_bytes)
    
    buffer.seek(0)
    return buffer.getvalue()


st.title("QR Code Generator")
st.markdown("Generate single or batch QR codes with optional logo embedding")

tab_single, tab_batch = st.tabs(["Single QR Code", "Batch from CSV"])

with st.sidebar:
    st.header("QR Settings")
    
    st.subheader("Size & Border")
    qr_size = st.slider(
        "QR Size (box size)",
        min_value=5,
        max_value=20,
        value=10,
        help="Size of each box in the QR code pattern"
    )
    
    border_size = st.slider(
        "Border Size",
        min_value=1,
        max_value=10,
        value=4,
        help="White border around the QR code (in boxes)"
    )
    
    st.subheader("Error Correction")
    error_level_name = st.selectbox(
        "Error Correction Level",
        options=list(ERROR_CORRECTION_LEVELS.keys()),
        index=1,
        help="Higher levels allow more damage while still readable. Use 'H' when adding a logo."
    )
    error_correction = ERROR_CORRECTION_LEVELS[error_level_name]
    
    st.subheader("Colors")
    col1, col2 = st.columns(2)
    with col1:
        fg_color = st.color_picker("Foreground", "#000000")
    with col2:
        bg_color = st.color_picker("Background", "#FFFFFF")
    
    st.subheader("Logo")
    enable_logo = st.checkbox(
        "Enable Logo Embedding",
        help="When enabled, error correction is automatically set to 'H' (High)"
    )
    
    logo_file = None
    logo_image = None
    logo_size_percent = 20
    
    if enable_logo:
        logo_file = st.file_uploader(
            "Upload Logo",
            type=["png", "jpg", "jpeg"],
            help="Upload a logo image. PNG with transparent background recommended."
        )
        
        if logo_file:
            logo_image = Image.open(logo_file)
        
        logo_size_percent = st.slider(
            "Logo Size (%)",
            min_value=10,
            max_value=30,
            value=20,
            help="Logo size as percentage of QR code width (20-25% recommended)"
        )
        
        st.info("Error correction will be set to 'H' (High) automatically")

with tab_single:
    st.subheader("Generate Single QR Code")
    
    qr_content = st.text_area(
        "URL or Text",
        placeholder="https://example.com",
        help="Enter the URL or text to encode in the QR code"
    )
    
    generate_button = st.button("Generate QR Code", type="primary", use_container_width=True, key="single_gen")
    
    if generate_button:
        is_valid, error_msg = validate_inputs(qr_content, logo_image if enable_logo else None, enable_logo)
        
        if not is_valid:
            st.error(error_msg)
        else:
            with st.spinner("Generating QR code..."):
                try:
                    qr_image = generate_qr(
                        content=qr_content.strip(),
                        qr_size=qr_size,
                        border_size=border_size,
                        error_correction=error_correction,
                        fg_color=fg_color,
                        bg_color=bg_color,
                        logo_image=logo_image,
                        enable_logo=enable_logo,
                        logo_size_percent=logo_size_percent
                    )
                    
                    st.session_state["qr_image"] = qr_image
                    st.session_state["qr_content"] = qr_content.strip()
                    st.success("QR code generated successfully!")
                    
                except Exception as e:
                    st.error(f"Error generating QR code: {str(e)}")
    
    if "qr_image" in st.session_state:
        st.subheader("Preview")
        
        st.image(st.session_state["qr_image"], caption="Generated QR Code", use_container_width=False)
        
        img_bytes = image_to_bytes(st.session_state["qr_image"])
        
        safe_filename = "".join(c if c.isalnum() or c in "._-" else "_" for c in st.session_state.get("qr_content", "qrcode")[:30])
        filename = f"qr_{safe_filename}.png"
        
        st.download_button(
            label="Download QR Code (PNG)",
            data=img_bytes,
            file_name=filename,
            mime="image/png",
            use_container_width=True,
            key="single_download"
        )

with tab_batch:
    st.subheader("Batch Generate from CSV")
    
    st.markdown("""
    Upload a CSV file with the following columns:
    - **name** (optional): First name
    - **last_name** (optional): Last name  
    - **number** (optional): ID or phone number
    - **url** (required): URL or text to encode
    """)
    
    with st.expander("Download CSV Template"):
        template_csv = "name,last_name,number,url\nJohn,Doe,001,https://example.com/john\nJane,Smith,002,https://example.com/jane"
        st.download_button(
            "Download Template",
            data=template_csv,
            file_name="qr_template.csv",
            mime="text/csv"
        )
    
    csv_file = st.file_uploader(
        "Upload CSV File",
        type=["csv"],
        help="CSV with columns: name, last_name, number, url"
    )
    
    include_info_in_pdf = st.checkbox("Include user info in PDF", value=True, help="Show name, number, and URL below each QR code in the PDF")
    
    batch_button = st.button("Generate Batch QR Codes", type="primary", use_container_width=True, key="batch_gen")
    
    if batch_button:
        if not csv_file:
            st.error("Please upload a CSV file.")
        elif enable_logo and logo_image is None:
            st.error("Please upload a logo image or disable logo embedding.")
        else:
            records, error_msg = parse_csv(csv_file)
            
            if error_msg:
                st.error(error_msg)
            else:
                with st.spinner(f"Generating {len(records)} QR codes..."):
                    try:
                        qr_entries = []
                        progress_bar = st.progress(0)
                        
                        for i, record in enumerate(records):
                            qr_img = generate_qr(
                                content=record["url"],
                                qr_size=qr_size,
                                border_size=border_size,
                                error_correction=error_correction,
                                fg_color=fg_color,
                                bg_color=bg_color,
                                logo_image=logo_image,
                                enable_logo=enable_logo,
                                logo_size_percent=logo_size_percent
                            )
                            
                            entry = {
                                "row": record["row"],
                                "name": record["name"],
                                "last_name": record["last_name"],
                                "number": record["number"],
                                "url": record["url"],
                                "image": qr_img
                            }
                            qr_entries.append(entry)
                            progress_bar.progress((i + 1) / len(records))
                        
                        st.session_state["batch_entries"] = qr_entries
                        st.success(f"Generated {len(qr_entries)} QR codes successfully!")
                        
                    except Exception as e:
                        st.error(f"Error generating batch: {str(e)}")
    
    if "batch_entries" in st.session_state and st.session_state["batch_entries"]:
        entries = st.session_state["batch_entries"]
        
        st.subheader(f"Preview ({len(entries)} QR codes)")
        
        cols = st.columns(3)
        for i, entry in enumerate(entries[:6]):
            with cols[i % 3]:
                caption = f"{entry.get('name', '')} {entry.get('last_name', '')}".strip() or f"QR #{entry['row']}"
                st.image(entry["image"], caption=caption, use_container_width=True)
        
        if len(entries) > 6:
            st.info(f"Showing first 6 of {len(entries)} QR codes")
        
        st.subheader("Download Options")
        
        col_pdf, col_zip = st.columns(2)
        
        with col_pdf:
            pdf_bytes = create_batch_pdf(entries, include_info=include_info_in_pdf)
            st.download_button(
                label="Download PDF Sheet",
                data=pdf_bytes,
                file_name="qr_codes_batch.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        
        with col_zip:
            zip_bytes = create_batch_zip(entries)
            st.download_button(
                label="Download All PNGs (ZIP)",
                data=zip_bytes,
                file_name="qr_codes_batch.zip",
                mime="application/zip",
                use_container_width=True
            )

with st.expander("Tips for best results"):
    st.markdown("""
    - **Logo Size**: Keep logo size between 20-25% for best scanability
    - **Error Correction**: Use 'H' (High) when embedding logos
    - **Colors**: Ensure good contrast between foreground and background
    - **Testing**: Always test your QR codes with a scanner before publishing
    - **CSV Format**: Make sure your CSV is properly formatted with headers
    """)
