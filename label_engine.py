# ------------------------------------------------------------
# Label Engine
# خواندن قالب JSON + تولید لیبل نهایی برای چاپ
# ------------------------------------------------------------

import os
import json
import win32print
import win32ui
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, ImageWin
import qrcode
from barcode import Code128
from barcode.writer import ImageWriter


# ------------------ تنظیمات ------------------

TEMPLATE_PATH = "temps/label_template.json"
OUTPUT_DIR = "temps/output"
DPI = 300  # دقت چاپ واقعی

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ------------------ ابزار تبدیل mm → px ------------------


def mm_to_px(mm):
    return int(mm * DPI / 25.4)


# ------------------ کلاس اصلی ------------------


class LabelEngine:
    def __init__(self, template_path=None):
        if template_path is None:
            template_path = TEMPLATE_PATH  # پیش‌فرض: قالب کاربر

        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template not found: {template_path}")

        with open(template_path, "r", encoding="utf-8") as f:
            self.template = json.load(f)

    # --------------------------------------------------------
    def center_x(self, elem_width_px):
        return int((self.label_width_px - elem_width_px) / 2)

    def render(
        self,
        title: str,
        barcode_value: str,
        qr_value: str,
        output_name: str = "label.png",
    ):
        label_cfg = self.template["label"]

        W = mm_to_px(label_cfg["width_mm"])
        H = mm_to_px(label_cfg["height_mm"])

        self.label_width_px = W
        self.label_height_px = H

        elems = self.template["elements"]

        img = Image.new("RGB", (W, H), "white")
        draw = ImageDraw.Draw(img)

        # ------------------ Title ------------------
        title_cfg = elems["title"]

        font_size = title_cfg.get("font_size", 32)
        y = mm_to_px(title_cfg.get("y_mm", 5))

        try:
            font = ImageFont.truetype("fonts/AdobeArabic-Regular.ttf", font_size)
        except:
            font = ImageFont.load_default()

        # ---------- FIX فارسی / عربی ----------
        reshaped_text = arabic_reshaper.reshape(title)
        bidi_text = get_display(reshaped_text)

        # اندازه متن
        bbox = draw.textbbox((0, 0), bidi_text, font=font)
        text_w = bbox[2] - bbox[0]

        # وسط‌چین واقعی
        if title_cfg.get("align") == "center":
            x = (W - text_w) // 2
        else:
            x = 0

        draw.text((x, y), bidi_text, fill="black", font=font)

        # ------------------ Logo ------------------
        logo_cfg = elems.get("logo")

        if logo_cfg:
            logo_path = logo_cfg.get("path", "")
            if logo_path and os.path.exists(logo_path):
                logo = Image.open(logo_path).convert("RGBA")
                logo = logo.resize((logo_cfg["w"], logo_cfg["h"]))
                img.paste(logo, (logo_cfg["x"], logo_cfg["y"]), logo)

        # ------------------ Barcode ------------------
        bar_cfg = elems["barcode"]

        barcode_h = mm_to_px(bar_cfg["height_mm"])
        barcode_w = self.label_width_px

        barcode_img = Code128(barcode_value, writer=ImageWriter()).render(
            writer_options={"module_width": 0.4, "module_height": 15}
        )
        barcode_img = barcode_img.resize((barcode_w, barcode_h))

        x = 0
        y = mm_to_px(bar_cfg["y_mm"])

        img.paste(barcode_img, (x, y))

        # ------------------ QR ------------------
        qr_cfg = elems["qr"]

        qr_size = mm_to_px(qr_cfg["size_mm"])
        x = self.center_x(qr_size)
        y = mm_to_px(qr_cfg["y_mm"])

        qr = qrcode.make(qr_value).resize((qr_size, qr_size))
        img.paste(qr, (x, y))

        # ------------------ Save ------------------
        out_path = os.path.join(OUTPUT_DIR, output_name)
        img.save(out_path, dpi=(DPI, DPI))

        return out_path

    def print_to_windows_printer(self, image_path):
        """
        چاپ دقیق لیبل روی پرینتر پیش‌فرض ویندوز
        """

        if not os.path.exists(image_path):
            raise FileNotFoundError("فایل لیبل یافت نشد")

        # پرینتر پیش‌فرض
        printer_name = win32print.GetDefaultPrinter()

        # باز کردن تصویر
        img = Image.open(image_path)

        # اندازه واقعی (میلی‌متر → اینچ → پیکسل)
        width_mm = self.template["label"]["width_mm"]
        height_mm = self.template["label"]["height_mm"]

        width_in = width_mm / 25.4
        height_in = height_mm / 25.4

        dpi = 300  # استاندارد لیبل
        width_px = int(width_in * dpi)
        height_px = int(height_in * dpi)

        img = img.resize((width_px, height_px), Image.LANCZOS)

        # شروع چاپ
        hDC = win32ui.CreateDC()
        hDC.CreatePrinterDC(printer_name)

        hDC.StartDoc("Label Print")
        hDC.StartPage()

        dib = ImageWin.Dib(img)
        dib.draw(hDC.GetHandleOutput(), (0, 0, width_px, height_px))

        hDC.EndPage()
        hDC.EndDoc()
        hDC.DeleteDC()
