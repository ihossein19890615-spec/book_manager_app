# -*- coding: utf-8 -*-
import os, json, shutil
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFrame, QPushButton, QComboBox, QMessageBox, QFileDialog
)
from PyQt5.QtCore import Qt

class SettingsPage(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.init_ui()

    def box(self, title):
        f = QFrame()
        f.setStyleSheet("QFrame { background:#f7f9ff; border:1px solid #e5e7eb; border-radius:12px; }")
        l = QVBoxLayout(f); l.setContentsMargins(16,12,16,12); l.setSpacing(6)
        lbl = QLabel(title); lbl.setStyleSheet("font-weight:bold; color:#0b2a66;")
        l.addWidget(lbl)
        return f, l

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20,20,20,20); root.setSpacing(10)

        title = QLabel("⚙️ الإعدادات العامة")
        title.setStyleSheet("font-weight:bold; font-size:16pt; color:#0b2a66;")
        root.addWidget(title)

        # --- Theme ---
        bx_theme, ly_theme = self.box("🎨 المظهر العام")
        self.cmb_theme = QComboBox()
        self.cmb_theme.addItems(["افتراضي", "غامق", "فاتح"])
        btn_save_theme = QPushButton("💾 حفظ المظهر")
        btn_save_theme.clicked.connect(self.save_theme)
        ly_theme.addWidget(self.cmb_theme)
        ly_theme.addWidget(btn_save_theme)
        root.addWidget(bx_theme)

        # --- طباعة ---
        bx_print, ly_print = self.box("🖨️ إعدادات الطباعة")
        self.cmb_template = QComboBox()
        self.cmb_template.addItems(["بجانب بعض (افتراضي)", "فوق بعض (Stacked)"])
        btn_apply_template = QPushButton("💾 حفظ الإعداد")
        btn_apply_template.clicked.connect(self.save_print_template)
        ly_print.addWidget(self.cmb_template)
        ly_print.addWidget(btn_apply_template)
        root.addWidget(bx_print)

        # --- تقارير ---
        bx_export, ly_export = self.box("🧾 التصدير والتقارير")
        btn_excel = QPushButton("📊 تصدير الكتب إلى Excel")
        btn_pdf   = QPushButton("📄 تقرير PDF للإحصاءات")
        for b in [btn_excel, btn_pdf]:
            b.setStyleSheet("background:#0f62fe; color:white; border-radius:8px; padding:8px;")
        btn_excel.clicked.connect(self.export_excel)
        btn_pdf.clicked.connect(self.export_pdf)
        ly_export.addWidget(btn_excel)
        ly_export.addWidget(btn_pdf)
        root.addWidget(bx_export)

        # --- النسخ الاحتياطية ---
        bx_backup, ly_backup = self.box("📦 النسخ الاحتياطية")
        btn_backup_now = QPushButton("🧰 إنشاء نسخة احتياطية الآن")
        btn_backup_now.clicked.connect(self.backup_now)
        btn_restore = QPushButton("♻️ استعادة نسخة احتياطية")
        btn_restore.clicked.connect(self.restore_backup)
        ly_backup.addWidget(btn_backup_now)
        ly_backup.addWidget(btn_restore)
        root.addWidget(bx_backup)

        root.addStretch(1)

    def save_theme(self):
        mode = self.cmb_theme.currentText()
        cfg = {}
        if os.path.exists("settings.json"):
            try:
                import json
                with open("settings.json","r",encoding="utf-8") as f: cfg = json.load(f)
            except: pass
        cfg["theme"] = mode
        with open("settings.json","w",encoding="utf-8") as f:
            import json; json.dump(cfg, f, ensure_ascii=False, indent=2)
        QMessageBox.information(self, "تم", "تم حفظ المظهر. أعد تشغيل التطبيق لتطبيقه بالكامل.")

    def save_print_template(self):
        cfg_path = "settings.json"
        os.makedirs(os.path.dirname(cfg_path) or ".", exist_ok=True)
        mode = "side_by_side" if self.cmb_template.currentIndex() == 0 else "stacked"
        data = {}
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f: data = json.load(f)
            except Exception: pass
        data["template"] = mode
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        QMessageBox.information(self, "تم", f"تم حفظ نمط الطباعة: {mode}")

    def export_excel(self):
        from reports import export_books_to_excel
        path = export_books_to_excel()
        QMessageBox.information(self, "تم", f"✅ تم حفظ الملف في: {path}")

    def export_pdf(self):
        from reports import export_summary_pdf
        path = export_summary_pdf()
        QMessageBox.information(self, "تم", f"✅ تم إنشاء التقرير PDF في: {path}")

    def backup_now(self):
        try:
            dst = self.db.backup.make_backup()
            QMessageBox.information(self, "تم", f"✅ تم إنشاء نسخة احتياطية: {dst}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل النسخ الاحتياطي: {e}")

    def restore_backup(self):
        path, _ = QFileDialog.getOpenFileName(self, "اختر نسخة احتياطية", "backups", "Database (*.db)")
        if not path: return
        from shutil import copy2
        from PyQt5.QtWidgets import QMessageBox
        confirm = QMessageBox.question(self, "تأكيد", "هل تريد استبدال قاعدة البيانات الحالية؟", QMessageBox.Yes | QMessageBox.No)
        if confirm == QMessageBox.Yes:
            try:
                copy2(path, "library.db")
                QMessageBox.information(self, "تم", "✅ تمت الاستعادة بنجاح، يرجى إعادة تشغيل البرنامج.")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل الاستعادة: {e}")
