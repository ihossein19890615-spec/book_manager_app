# -*- coding: utf-8 -*-
import os
import qrcode

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
from barcode import Code128
from barcode.writer import ImageWriter


class CodesPage(QWidget):
    def __init__(self, db, print_manager):
        super().__init__()
        self.db = db
        self.print_manager = print_manager
        self.selected_book = None
        self._current_prefix = None
        self.init_ui()
        self.load_books()

    # --------------------------------------------------
    # UI (بدون تغییر)
    # --------------------------------------------------
    def init_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(20)

        self.list = QListWidget()
        self.list.setFixedWidth(300)
        self.list.itemClicked.connect(self.select_book)
        self.list.setStyleSheet(
            """
            QListWidget {
                background: #f9fafb;
                border-radius: 12px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 10px;
                margin: 5px;
                border-radius: 8px;
            }
            QListWidget::item:selected {
                background: #0f62fe;
                color: white;
            }
        """
        )
        root.addWidget(self.list)

        right = QVBoxLayout()
        right.setSpacing(15)

        self.lbl_title = QLabel("اختر كتاباً")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet(
            """
            font-size: 18pt;
            font-weight: bold;
            color: #0b2a66;
        """
        )
        right.addWidget(self.lbl_title)

        preview = QHBoxLayout()
        preview.setSpacing(20)

        self.qr_view = QLabel("QR")
        self.qr_view.setFixedSize(200, 200)
        self._style_preview(self.qr_view)

        self.bar_view = QLabel("Barcode")
        self.bar_view.setFixedSize(320, 140)
        self._style_preview(self.bar_view)

        preview.addWidget(self.qr_view)
        preview.addWidget(self.bar_view)
        right.addLayout(preview)

        btns = QHBoxLayout()
        btns.setSpacing(15)

        self.btn_qr = QPushButton("🔲 توليد QR")
        self.btn_bar = QPushButton("🏷️ توليد باركود")

        for b in (self.btn_qr, self.btn_bar):
            b.setEnabled(False)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(
                """
                QPushButton {
                    padding: 12px;
                    border-radius: 10px;
                    font-size: 14pt;
                    background: #e0e0e0;
                }
                QPushButton:enabled {
                    background: #0f62fe;
                    color: white;
                }
                QPushButton:hover:enabled {
                    background: #0353e9;
                }
            """
            )

        self.btn_qr.clicked.connect(self.make_qr)
        self.btn_bar.clicked.connect(self.make_barcode)

        btns.addWidget(self.btn_qr)
        btns.addWidget(self.btn_bar)
        right.addLayout(btns)
        right.addStretch()

        root.addLayout(right)

    def _style_preview(self, lbl):
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(
            """
            QLabel {
                background: white;
                border: 2px dashed #c6c6c6;
                border-radius: 12px;
                color: #999;
                font-size: 12pt;
            }
        """
        )

    # --------------------------------------------------
    # Data
    # --------------------------------------------------
    def load_books(self):
        self.list.clear()
        for book in self.db.get_books():
            item = QListWidgetItem(f"{book[1]}  •  {book[4]} نسخة")
            item.setData(Qt.UserRole, book)
            self.list.addItem(item)

    def select_book(self, item):
        self.selected_book = item.data(Qt.UserRole)
        book_id = self.selected_book[0]

        # ✅ prefix فقط از دیتابیس
        prefix = self.db.get_book_prefix(book_id)
        if not prefix:
            QMessageBox.critical(self, "خطأ", "لا يوجد prefix لهذا الكتاب.")
            return

        self._current_prefix = prefix
        self.lbl_title.setText(self.selected_book[1])

        self.btn_qr.setEnabled(True)
        self.btn_bar.setEnabled(True)

        self.show_images()

    # --------------------------------------------------
    # Paths (پایدار با prefix دیتابیس)
    # --------------------------------------------------
    def _paths(self):
        if not self._current_prefix:
            return None, None, None

        folder = os.path.join("codes", self._current_prefix)
        os.makedirs(folder, exist_ok=True)

        return (
            os.path.join(folder, "qr.png"),
            os.path.join(folder, "barcode.png"),
            folder,
        )

    # --------------------------------------------------
    def select_book_by_id(self, book_id):
        """
        انتخاب کتاب از روی ID (برای فراخوانی از BooksPage)
        """
        for i in range(self.list.count()):
            item = self.list.item(i)
            book = item.data(Qt.UserRole)
            if book and book[0] == book_id:
                self.list.setCurrentItem(item)
                self.select_book(item)
                return

    # --------------------------------------------------
    # Physical existence check (برای تیک‌ها)
    # --------------------------------------------------
    def codes_exist(self):
        qr_path, bar_path, _ = self._paths()
        if not qr_path:
            return False, False
        return os.path.exists(qr_path), os.path.exists(bar_path)

    # --------------------------------------------------
    # QR
    # --------------------------------------------------
    def make_qr(self):
        if not self.selected_book:
            return

        book_id = self.selected_book[0]

        # فقط خواندن از دیتابیس (هیچ تولید جدیدی در اینجا نداریم)
        serial = self.db.get_book_prefix(book_id)
        if not serial:
            QMessageBox.warning(self, "خطأ", "لا توجد نسخ فعّالة لهذا الكتاب.")
            return

        qr_path, _, _ = self._paths()

        try:
            # اگر قبلاً ساخته شده، دوباره نساز
            if not os.path.exists(qr_path):
                qrcode.make(serial).save(qr_path)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل إنشاء QR:\n{e}")
            return

        self.show_images()
        self._notify_books_page_refresh()

    # --------------------------------------------------
    # Barcode
    # --------------------------------------------------
    def make_barcode(self):
        if not self.selected_book:
            return

        book_id = self.selected_book[0]

        serial = self.db.get_book_prefix(book_id)
        if not serial:
            QMessageBox.warning(self, "خطأ", "لا توجد نسخ فعّالة لهذا الكتاب.")
            return

        _, bar_path, _ = self._paths()

        try:
            # python-barcode مسیر بدون پسوند می‌خواهد
            if not os.path.exists(bar_path):
                Code128(serial, writer=ImageWriter()).save(bar_path[:-4])
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل إنشاء الباركود:\n{e}")
            return

        self.show_images()
        self._notify_books_page_refresh()

    # --------------------------------------------------
    # Preview
    # --------------------------------------------------
    def show_images(self):
        qr_path, bar_path, _ = self._paths()

        self.qr_view.setText("QR")
        self.bar_view.setText("Barcode")
        self.qr_view.setPixmap(QPixmap())
        self.bar_view.setPixmap(QPixmap())

        if qr_path and os.path.exists(qr_path):
            self.qr_view.setText("")
            self.qr_view.setPixmap(
                QPixmap(qr_path).scaled(
                    180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )

        if bar_path and os.path.exists(bar_path):
            self.bar_view.setText("")
            self.bar_view.setPixmap(
                QPixmap(bar_path).scaled(
                    300, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )

    # --------------------------------------------------
    # Notify BooksPage
    # --------------------------------------------------
    def _notify_books_page_refresh(self):
        try:
            win = self.window()
            if hasattr(win, "page_books") and win.page_books:
                win.page_books.load_books()
        except:
            pass
