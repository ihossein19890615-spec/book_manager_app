# -*- coding: utf-8 -*-
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QFrame, QVBoxLayout
from PyQt5.QtCore import Qt

from print_designer.designer import PrintTemplateDesigner


class TemplateDesignerPage(QWidget):
    def __init__(self):
        super().__init__()

        # ───────────────────────────────────────────
        # پنل کامل صفحه (پس‌زمینه روشن + ارتفاع کامل)
        # ───────────────────────────────────────────
        wrapper = QFrame()
        wrapper.setStyleSheet(
            """
            QFrame {
                background: #f2f4f8;
                border: none;
            }
        """
        )

        main = QHBoxLayout(wrapper)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        # ───────────────────────────────────────────
        # لود کردن طراح قالب واقعی
        # ───────────────────────────────────────────
        self.designer = PrintTemplateDesigner()

        # سایدبار طراح قالب هم‌عرض پنل اصلی خواهد بود
        # self.designer.sidebar.setParent(wrapper)

        # ───────────────────────────────────────────
        # اضافه کردن به صفحه
        # ───────────────────────────────────────────
        # main.addWidget(self.designer.sidebar)     # ← سمت راست می‌چسبد
        main.addWidget(self.designer)  # ← محتوای طراح سمت چپ

        # ───────────────────────────────────────────
        # لایه نهایی صفحه
        # ───────────────────────────────────────────
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(wrapper)
