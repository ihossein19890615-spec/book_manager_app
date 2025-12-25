# -*- coding: utf-8 -*-
import os
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCursor, QPixmap
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton,
    QLineEdit,
    QSpinBox,
    QMessageBox,
    QGridLayout,
    QMenu,
    QDialog,
)


class BooksPage(QWidget):
    def __init__(self, db, print_manager, dashboard_refresh_cb=None):
        super().__init__()
        self.db = db
        self.print_manager = print_manager
        self.dashboard_refresh = dashboard_refresh_cb

        self.all_books = []  # لیست کامل از get_books برای فیلتر
        self.init_ui()
        self.load_books()

    # ---------------------------------------------------------
    # UI
    # ---------------------------------------------------------
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("📚 إدارة الكتب")
        title.setStyleSheet("font-weight:bold; font-size:15pt; color:#0b2a66;")
        layout.addWidget(title)

        # ---------------- جستجو زنده ----------------
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 بحث سريع عن اسم الكتاب أو المؤلف…")
        self.txt_search.textChanged.connect(self.filter_books)
        layout.addWidget(self.txt_search)

        # ---------------- فرم افزودن کتاب ----------------
        form = QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("اسم الكتاب")
        self.txt_author = QLineEdit()
        self.txt_author.setPlaceholderText("المؤلف")
        self.txt_cat = QLineEdit()
        self.txt_cat.setPlaceholderText("التصنيف")
        self.spn_copies = QSpinBox()
        self.spn_copies.setRange(1, 5000)
        self.spn_copies.setValue(1)

        self.btn_add = QPushButton("➕ إضافة كتاب")
        self.btn_add.setStyleSheet(
            "background:#0f62fe; color:white; border-radius:8px; padding:8px;"
        )
        self.btn_add.clicked.connect(self.add_book)

        form.addWidget(self.txt_title, 0, 0)
        form.addWidget(self.txt_author, 0, 1)
        form.addWidget(self.txt_cat, 0, 2)
        form.addWidget(self.spn_copies, 0, 3)
        form.addWidget(self.btn_add, 1, 0, 1, 4)

        layout.addLayout(form)

        # ---------------- جدول کتاب ----------------
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["اسم الكتاب", "المؤلف", "التصنيف", "النسخ", "الباركود", "QR", "الطباعة"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setStyleSheet(
            """
            QHeaderView::section {
                background-color: #e8eef7;      /* پس‌زمینه هدر */
                color: #0b2a66;                 /* رنگ متن */
                padding: 6px;
                border: 1px solid #cfd8e3;
                font-weight: bold;
            }
        """
        )
        self.table.setAlternatingRowColors(True)

        # ویرایش فقط با دابل کلیک روی ستون‌های متنی
        self.table.setEditTriggers(QTableWidget.DoubleClicked)
        self.table.cellChanged.connect(self.save_cell_edit)
        self.table.cellDoubleClicked.connect(self.open_copies_page)

        # منوی راست‌کلیک
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.open_menu)

        layout.addWidget(self.table)

        # ---------------- حذف کتاب ----------------
        self.btn_del = QPushButton("🗑️ حذف الكتاب المحدد")
        self.btn_del.setStyleSheet(
            "background:#d62728; color:white; border-radius:8px; padding:8px;"
        )
        self.btn_del.clicked.connect(self.delete_selected)
        layout.addWidget(self.btn_del)

    # ---------------------------------------------------------
    # بارگذاری کتاب
    # ---------------------------------------------------------
    def load_books(self):
        """دریافت لیست کامل کتاب‌ها از دیتابیس و رندر در جدول"""
        books = (
            self.db.get_books()
        )  # انتظار: (id, title, author, category, copies, created_at, ...)
        self.all_books = list(books)
        self.render_books(books)

    def render_books(self, books):
        """پر کردن جدول بر اساس لیست books"""
        self.table.blockSignals(True)
        self.table.setRowCount(0)

        for book in books:
            # book حداقل 5 ستون اول را دارد
            book_id, title, author, cat, copies, *rest = book

            row = self.table.rowCount()
            self.table.insertRow(row)

            # ستون 0: عنوان (قابل ویرایش) + نگه‌داری book_id در UserRole
            item_title = QTableWidgetItem(title)
            item_title.setData(Qt.UserRole, int(book_id))
            self._style_text_item(item_title)
            self.table.setItem(row, 0, item_title)

            # ستون 1: نویسنده (قابل ویرایش)
            item_author = QTableWidgetItem(author or "")
            self._style_text_item(item_author)
            self.table.setItem(row, 1, item_author)

            # ستون 2: دسته‌بندی (قابل ویرایش)
            item_cat = QTableWidgetItem(cat or "")
            self._style_text_item(item_cat)
            self.table.setItem(row, 2, item_cat)

            # ستون 3: تعداد نسخه‌های متوفر (فقط خواندنی)
            item_copies = QTableWidgetItem(str(copies))
            item_copies.setTextAlignment(Qt.AlignCenter)
            item_copies.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            self.table.setItem(row, 3, item_copies)

            # ستون 4 و 5: وضعیت بارکد / QR (فقط خواندنی)
            has_barcode = self.db.book_has_barcode(book_id)
            has_qr = self.db.book_has_qrcode(book_id)

            item_bc = QTableWidgetItem("✔" if has_barcode else "✘")
            item_bc.setForeground(Qt.darkGreen if has_barcode else Qt.red)
            item_bc.setTextAlignment(Qt.AlignCenter)
            item_bc.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)

            item_qr = QTableWidgetItem("✔" if has_qr else "✘")
            item_qr.setForeground(Qt.darkGreen if has_qr else Qt.red)
            item_qr.setTextAlignment(Qt.AlignCenter)
            item_qr.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)

            self.table.setItem(row, 4, item_bc)
            self.table.setItem(row, 5, item_qr)

            # دکمه چاپ
            btn_print = QPushButton("🖨️")
            btn_print.setCursor(Qt.PointingHandCursor)
            btn_print.setStyleSheet(
                """
                QPushButton {
                    background-color: #198038;
                    color: white;
                    border-radius: 8px;
                    padding: 5px 8px;
                }
                QPushButton:hover {
                    background-color: #24a148;
                }
            """
            )
            btn_print.clicked.connect(self.print_label_for_selected)
            self.table.setCellWidget(row, 6, btn_print)

        self.table.blockSignals(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    def print_label_for_selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار كتاب")
            return

        item = self.table.item(row, 0)
        if not item:
            QMessageBox.warning(self, "خطأ", "بيانات الكتاب غير صالحة")
            return

        book_id = item.data(Qt.UserRole)

        # --- اطلاعات کتاب از دیتابیس ---
        book = self.db.get_book_by_id(book_id)
        if not book:
            QMessageBox.warning(self, "خطأ", "الكتاب غير موجود")
            return

        title = book["title"]

        # --- prefix فقط از دیتابیس ---
        prefix = self.db.get_book_prefix(book_id)
        if not prefix:
            QMessageBox.critical(self, "خطأ", "Prefix غير موجود لهذا الكتاب")
            return

        # --- مسیر کدهای ساخته‌شده ---
        codes_dir = os.path.join("codes", prefix)
        qr_path = os.path.join(codes_dir, "qr.png")
        bar_path = os.path.join(codes_dir, "barcode.png")

        if not os.path.exists(qr_path) or not os.path.exists(bar_path):
            QMessageBox.warning(
                self,
                "تنبيه",
                "الباركود أو QR غير منشأ بعد.\nيرجى إنشاؤهما من صفحة الأكواد.",
            )
            return

        try:
            self.print_manager.print_book_label(book_id, mode="system")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    def _style_text_item(self, item: QTableWidgetItem):
        """استایل مشترک برای سلول‌های متنی قابل ویرایش"""
        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

    # ---------------------------------------------------------
    # فیلتر کتاب
    # ---------------------------------------------------------
    def filter_books(self):
        """جستجوی زنده بین کتاب‌ها بدون تغییر ظاهر برنامه"""
        text = self.txt_search.text().strip().lower()
        if not text:
            self.render_books(self.all_books)
            return

        filtered = []
        for book in self.all_books:
            book_id, title, author, cat, copies, *rest = book
            t = (title or "").lower()
            a = (author or "").lower()
            c = (cat or "").lower()
            if text in t or text in a or text in c:
                filtered.append(book)

        self.render_books(filtered)

    # ---------------------------------------------------------
    # افزودن کتاب
    # ---------------------------------------------------------
    def add_book(self):
        title = self.txt_title.text().strip()
        author = self.txt_author.text().strip()
        cat = self.txt_cat.text().strip()
        copies = self.spn_copies.value()

        if not title:
            QMessageBox.warning(self, "تنبيه", "❗ يرجى إدخال اسم الكتاب.")
            return

        self.db.add_book(title, author, cat, copies)
        self.db.log_action(self.db.current_user, "إضافة كتاب", title)
        QMessageBox.information(self, "تم", f"✔ تم إضافة الكتاب ({copies} نسخة)")

        self.txt_title.clear()
        self.txt_author.clear()
        self.txt_cat.clear()
        self.spn_copies.setValue(1)

        self.load_books()
        if callable(self.dashboard_refresh):
            self.dashboard_refresh()

    # ---------------------------------------------------------
    # ویرایش سلول (عنوان / مؤلف / تصنيف)
    # ---------------------------------------------------------
    def _get_cell_text(self, row, col):
        item = self.table.item(row, col)
        return item.text().strip() if item else ""

    def save_cell_edit(self, row, col):
        """ذخیره تغییر سلول"""
        if row < 0:
            return
        # فقط روی سه ستون اول اجازه ویرایش داریم
        if col not in (0, 1, 2):
            return

        item_title = self.table.item(row, 0)
        if not item_title:
            return

        book_id = item_title.data(Qt.UserRole)
        if book_id is None:
            return

        title = self._get_cell_text(row, 0)
        author = self._get_cell_text(row, 1)
        cat = self._get_cell_text(row, 2)

        if not title:
            QMessageBox.warning(self, "خطأ", "اسم الكتاب لا يمكن أن يكون فارغاً.")
            self.load_books()
            return

        # ذخیره در دیتابیس
        self.db.update_book_info(int(book_id), title, author, cat)
        self.db.log_action(self.db.current_user, "تعديل كتاب", title)

        # به‌روزرسانی حافظه و جدول
        self.load_books()
        if callable(self.dashboard_refresh):
            self.dashboard_refresh()

    # ---------------------------------------------------------
    # یافتن کتاب از ردیف جدول
    # ---------------------------------------------------------
    def get_book_by_row(self, row):
        """برگرداندن رکورد کامل کتاب بر اساس book_id ذخیره‌شده در ستون ۰"""
        if row < 0:
            return None
        item_title = self.table.item(row, 0)
        if not item_title:
            return None
        book_id = item_title.data(Qt.UserRole)
        if book_id is None:
            return None

        for b in self.all_books:
            if b[0] == book_id:
                return b
        return None

    # ---------------------------------------------------------
    # منوی راست‌کلیک
    # ---------------------------------------------------------
    def open_menu(self, pos):
        row = self.table.currentRow()
        if row < 0:
            return

        book = self.get_book_by_row(row)
        if not book:
            return

        menu = QMenu()
        act_pdf = menu.addAction("📄 توليد PDF الباركود/QR")
        act_view = menu.addAction("📦 عرض النسخ")
        act_del = menu.addAction("🗑️ حذف الكتاب")

        action = menu.exec_(QCursor.pos())
        if not action:
            return

        if action == act_pdf:
            self.print_label_for_selected()
        elif action == act_view:
            self.open_copies_page(row)
        elif action == act_del:
            self.delete_selected()

    # ---------------------------------------------------------
    # حذف کتاب (فقط ادمین)
    # ---------------------------------------------------------
    def delete_selected(self):
        if self.db.current_user_role != "admin":
            QMessageBox.warning(self, "رفض", "❌ هذا الإجراء مسموح للمسؤول فقط.")
            return

        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "❗ يرجى اختيار كتاب.")
            return

        book = self.get_book_by_row(row)
        if not book:
            return

        book_id, title = book[0], book[1]

        if (
            QMessageBox.question(self, "تأكيد", f"هل تريد حذف '{title}'؟")
            != QMessageBox.Yes
        ):
            return

        self.db.archive_deleted_book(book_id, self.db.current_user)
        self.db.log_action(self.db.current_user, "حذف كتاب", title)

        self.load_books()
        if callable(self.dashboard_refresh):
            self.dashboard_refresh()

    # ---------------------------------------------------------
    # نمایش نسخه‌ها از طریق دوبل کلیک
    # ---------------------------------------------------------
    def open_copies_page(self, row, col=None):
        book = self.get_book_by_row(row)
        if not book:
            return

        book_id = book[0]

        win = self.window()
        # فراخوانی صفحه نسخه‌ها در تب بارکد
        if hasattr(win, "page_scan"):
            win.page_scan.open_book(book_id)
            win.switch_page(3)
