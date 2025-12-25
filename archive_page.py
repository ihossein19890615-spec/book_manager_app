# -*- coding: utf-8 -*-
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableWidget, QHeaderView,
    QTableWidgetItem, QPushButton, QHBoxLayout, QMessageBox
)
from PyQt5.QtCore import Qt


class ArchivePage(QWidget):
    """📁 صفحة عرض واستعادة الكتب المحذوفة (مع الحذف النهائي للمدير)"""
    def __init__(self, db, current_user="system", user_role="user"):
        super().__init__()
        self.db = db
        self.current_user = current_user
        self.user_role = user_role
        self.is_admin = (user_role == "admin")

        self.init_ui()
        self.refresh_table()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("📁 الأرشيف — الكتب المحذوفة")
        title.setStyleSheet("font-weight:bold; font-size:16pt; color:#0b2a66;")
        layout.addWidget(title)

        # دکمه‌های بالای جدول
        btn_row = QHBoxLayout()
        btn_refresh = QPushButton("🔄 تحديث القائمة")
        btn_refresh.setStyleSheet("background:#e0e0e0; border-radius:6px; padding:6px 10px;")
        btn_refresh.clicked.connect(self.refresh_table)
        btn_row.addWidget(btn_refresh)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        # جدول
        columns = ["العنوان", "المؤلف", "التصنيف", "النسخ", "المحذوف بواسطة", "التاريخ", "استعادة"]
        if self.is_admin:
            columns.append("الحذف النهائي")

        self.table = QTableWidget(0, len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("alternate-background-color:#f9f9f9; background:white;")
        layout.addWidget(self.table)

    def refresh_table(self):
        """تحديث بيانات الجدول"""
        data = self.db.list_deleted_books(200)

        self.table.setRowCount(0)

        for row in data:
            book_id, deleted_at, title, author, category, copies, deleted_by = row

            r = self.table.rowCount()
            self.table.insertRow(r)

            # ملء الجدول
            self.table.setItem(r, 0, QTableWidgetItem(str(title)))
            self.table.setItem(r, 1, QTableWidgetItem(str(author)))
            self.table.setItem(r, 2, QTableWidgetItem(str(category)))
            self.table.setItem(r, 3, QTableWidgetItem(str(copies)))
            self.table.setItem(r, 4, QTableWidgetItem(str(deleted_by)))
            self.table.setItem(r, 5, QTableWidgetItem(str(deleted_at)))

            # زر الاستعادة
            btn_restore = QPushButton("استعادة")
            btn_restore.setStyleSheet("""
                QPushButton {
                    background-color:#0f62fe;
                    color:white;
                    border:none;
                    border-radius:6px;
                    padding:6px 12px;
                    font-weight:bold;
                }
                QPushButton:hover { background-color:#0043ce; }
            """)
            btn_restore.clicked.connect(lambda _, bid=book_id: self.restore_book(bid))
            self.table.setCellWidget(r, 6, btn_restore)

            # زر حذف نهائي (للأدمن فقط)
            if self.is_admin:
                btn_delete = QPushButton("🗑️ حذف نهائي")
                btn_delete.setStyleSheet("""
                    QPushButton {
                        background-color:#da1e28;
                        color:white;
                        border:none;
                        border-radius:6px;
                        padding:6px 12px;
                        font-weight:bold;
                    }
                    QPushButton:hover { background-color:#a2191f; }
                """)
                btn_delete.clicked.connect(lambda _, bid=book_id: self.delete_permanently(bid))
                self.table.setCellWidget(r, 7, btn_delete)


    def restore_book(self, book_id):
        """📚 استعادة الكتاب إلى الجدول الرئيسي"""
        ok = self.db.restore_book_from_archive(book_id, self.current_user)
        if ok:
            QMessageBox.information(self, "تمت الاستعادة", "تم استعادة الكتاب بنجاح ✅")
            self.refresh_table()
            # رفرش داشبورد بعد الاستعادة
            if hasattr(self.db, "dashboard_refresh") and callable(self.db.dashboard_refresh):
                self.db.dashboard_refresh()
        else:
            QMessageBox.warning(self, "خطأ", "لم يتم العثور على الكتاب أو حدث خطأ أثناء الاستعادة!")

    def delete_permanently(self, book_id):
        """🗑️ حذف نهائي من الأرشيف (للمدير فقط)"""
        if not self.is_admin:
            QMessageBox.warning(self, "غير مسموح", "هذا الإجراء متاح فقط للمسؤول.")
            return

        confirm = QMessageBox.question(
            self,
            "تأكيد الحذف النهائي",
            "هل أنت متأكد أنك تريد حذف هذا الكتاب نهائياً من الأرشيف؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        ok = self.db.purge_deleted_book(book_id, self.current_user)
        if ok:
            QMessageBox.information(self, "تم", "تم حذف الكتاب نهائياً من الأرشيف ✅")
            self.refresh_table()
        else:
            QMessageBox.warning(self, "خطأ", "لم يتم العثور على الكتاب أو حدث خطأ أثناء الحذف!")
