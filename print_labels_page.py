# -*- coding: utf-8 -*-
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QLineEdit,
    QHBoxLayout, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QFileDialog
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from utils.barcode_print import build_labels_pdf


class PrintLabelsPage(QWidget):
    """
    صفحه کاملاً مستقل برای چاپ برچسب بارکد/QR
    بدون تغییر در ظاهر برنامه اصلی
    """
    def __init__(self, db):
        super().__init__()
        self.db = db

        self.setAttribute(Qt.WA_DeleteOnClose, False)

        self._build_ui()

    # ------------------------------------------------------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("🖨️ طباعة الباركود")
        title.setFont(QFont("Adobe Arabic", 20, QFont.Bold))
        title.setStyleSheet("color:#0b2a66;")
        root.addWidget(title)

        # جستجو
        search_box = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("اكتب اسم الكتاب أو جزء من الرقم...")
        btn_search = QPushButton("بحث")
        btn_search.clicked.connect(self.search)

        search_box.addWidget(self.txt_search)
        search_box.addWidget(btn_search)
        root.addLayout(search_box)

        # جدول نسخه‌ها
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["ID النسخة", "الكتاب", "الرمز"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        root.addWidget(self.table)

        # دکمه چاپ
        btn_print = QPushButton("طباعة PDF")
        btn_print.setStyleSheet("background:#0f62fe; color:white; padding:10px; border-radius:8px;")
        btn_print.clicked.connect(self.print_pdf)
        root.addWidget(btn_print)

        self._ui_ready = True

    # ------------------------------------------------------
    def search(self):
        if not hasattr(self, "_ui_ready") or not self._ui_ready:
            return
        
        text = self.txt_search.text().strip()
        if not text:
            QMessageBox.warning(self, "خطأ", "اكتب كلمة للبحث.")
            return

        with self.db.connect() as conn:
            c = conn.cursor()
            q = f"""
                SELECT copies.serial_code, books.title, copies.id
                FROM copies
                JOIN books ON copies.book_id = books.id
                WHERE books.title LIKE ? OR copies.serial_code LIKE ?
                ORDER BY copies.id DESC
            """
            c.execute(q, (f"%{text}%", f"%{text}%"))
            rows = c.fetchall()

        self.table.setRowCount(0)
        for r in rows:
            serial, title, copy_id = r
            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(str(copy_id)))
            self.table.setItem(row, 1, QTableWidgetItem(title))
            self.table.setItem(row, 2, QTableWidgetItem(serial))

    # ------------------------------------------------------
    def print_pdf(self):
        count = self.table.rowCount()
        if count == 0:
            QMessageBox.warning(self, "خطأ", "لم يتم اختيار أي رموز للطباعة.")
            return

        serials = []
        for i in range(count):
            serial = self.table.item(i, 2).text()
            serials.append(serial)

        save_path, _ = QFileDialog.getSaveFileName(
            self, "حفظ ملف PDF", "labels.pdf", "PDF Files (*.pdf)"
        )

        if not save_path:
            return

        output = build_labels_pdf(serials, save_path)

        QMessageBox.information(self, "تم", f"تم إنشاء ملف الباركود:\n{output}")
