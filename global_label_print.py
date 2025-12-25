# ------------------------------------------------------------
# global_label_print.py
# یک رابط سراسری برای چاپ لیبل از هر جای پروژه
# ------------------------------------------------------------

import os
from PyQt5.QtWidgets import QMessageBox
from label_engine import print_label  # موتور اصلی چاپ

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(BASE_DIR, "temps")

OUTPUT_FILE = os.path.join(TEMP_DIR, "print_job.png")


def print_label_global(parent, barcode_value: str, qr_value: str):
    """
    استفاده سراسری:
        print_label_global(self, "BOOK-123", "https://qr/123")

    parent = صفحه‌ای که چاپ از آن درخواست شده (برای نمایش پیام)
    """

    if not barcode_value or not qr_value:
        QMessageBox.warning(parent, "بيانات ناقصة", "الباركود أو QR غير صالح.")
        return

    try:
        # تولید فایل لیبل
        output_path = print_label(
            barcode=barcode_value,
            qr=qr_value,
            output=OUTPUT_FILE
        )

        QMessageBox.information(
            parent,
            "تمّ بنجاح",
            f"تم توليد الملصق:\n{output_path}"
        )

        return output_path

    except Exception as e:
        QMessageBox.critical(
            parent,
            "خطأ أثناء الطباعة",
            f"حدث خطأ غير متوقع:\n{str(e)}"
        )
        return None
