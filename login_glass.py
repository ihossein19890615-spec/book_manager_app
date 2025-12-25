# -*- coding: utf-8 -*-
import os, sys
from PyQt5.QtCore import Qt, QTimer, QEasingCurve, QPropertyAnimation
from PyQt5.QtGui import QFont, QPixmap, QColor, QIcon, QPainter, QBrush
from PyQt5.QtWidgets import (
    QDialog, QLabel, QVBoxLayout, QLineEdit, QPushButton,
    QHBoxLayout, QGraphicsBlurEffect, QGraphicsDropShadowEffect, QWidget, QFrame
)

from utils.prefix_generator import arabic_to_latin_prefix

class GlassLogin(QDialog):
    def __init__(self, db, on_success_callback=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.role = None
        self.on_success = on_success_callback
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._build_ui()

    def _build_ui(self):
        # اندازه اولیه
        screen = self.screen().geometry()
        self.resize(screen.width(), screen.height())
        self.move(0, 0)

        # 🖼️ پس‌زمینه (bg.jpg)
        bg_path = "assets/bg.jpg"
        self.bg = QLabel(self)
        self.bg.setGeometry(self.rect())
        self.bg.setScaledContents(True)
        if os.path.exists(bg_path):
            pix = QPixmap(bg_path).scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        else:
            pix = QPixmap(1920, 1080)
            pix.fill(QColor("#1e293b"))
        self.bg.setPixmap(pix)

        # اثر تاری
        blur = QGraphicsBlurEffect()
        blur.setBlurRadius(40)
        self.bg.setGraphicsEffect(blur)

        # کارت لاگین
        self.card = QWidget(self)
        self.card.setFixedSize(420, 760)
        self.card.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.15);
                border-radius: 18px;
                border: 1px solid rgba(255, 255, 255, 0.4);
            }
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(45)
        shadow.setColor(QColor(0, 0, 0, 90))
        shadow.setOffset(0, 8)
        self.card.setGraphicsEffect(shadow)

        v = QVBoxLayout(self.card)
        v.setContentsMargins(40, 40, 40, 40)
        v.setSpacing(20)

        # لوگو
        logo_path = "assets/logo.png"
        self.logo = QLabel()
        if os.path.exists(logo_path):
            self.logo.setPixmap(QPixmap(logo_path).scaled(350, 350, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.logo.setAlignment(Qt.AlignCenter)
        v.addWidget(self.logo)

        # 🔒 عنوان
        frame_title = QFrame()
        frame_title.setFixedHeight(60)
        frame_title.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.12);
                border-radius: 10px;
                border: 1px solid rgba(255,255,255,0.25);
            }
        """)
        frame_layout = QVBoxLayout(frame_title)
        frame_layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("تسجيل الدخول")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color:white; font-size:17pt; font-weight:bold;")
        frame_layout.addWidget(title)
        v.addWidget(frame_title)

        # فیلد نام کاربری
        self.txt_user = QLineEdit()
        self.txt_user.setPlaceholderText("اسم المستخدم")
        self.txt_user.setStyleSheet(self._style_input())
        v.addWidget(self.txt_user)

        # فیلد رمز عبور + آیکون چشم
        eye_layout = QHBoxLayout()
        
        self.btn_eye = QPushButton()
        self.btn_eye.setCursor(Qt.PointingHandCursor)
        self.btn_eye.setIcon(QIcon("icons/eye.png"))
        self.btn_eye.setFixedSize(36, 36)
        self.btn_eye.setStyleSheet("background: transparent; border:none;")
        self.btn_eye.clicked.connect(self.toggle_password)
        eye_layout.addWidget(self.btn_eye)

        self.txt_pass = QLineEdit()
        self.txt_pass.setPlaceholderText("كلمة المرور")
        self.txt_pass.setEchoMode(QLineEdit.Password)
        self.txt_pass.setStyleSheet(self._style_input())
        eye_layout.addWidget(self.txt_pass)     
        v.addLayout(eye_layout)

        self.txt_user.setText("admin")
        self.txt_pass.setText("admin")

        # دکمه ورود
        self.btn_login = QPushButton("دخول")
        self.btn_login.setCursor(Qt.PointingHandCursor)
        self.btn_login.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0f62fe, stop:1 #4589ff);
                color: white;
                border: none;
                border-radius: 10px;
                padding: 10px;
                font-size: 14pt;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0353e9, stop:1 #1f70ff);
            }
        """)
        self.btn_login.clicked.connect(self.try_login)
        v.addWidget(self.btn_login)
        self.btn_login.setDefault(True)

        # برچسب خطا
        frame_error = QFrame()
        frame_error.setFixedHeight(60)
        frame_error.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.12);
                border-radius: 10px;
                border: 1px solid rgba(255,255,255,0.25);
            }
        """)
        frame = QVBoxLayout(frame_error)
        frame.setContentsMargins(0, 0, 0, 0)

        self.error = QLabel()
        self.error.setAlignment(Qt.AlignCenter)
        self.error.setStyleSheet("color:white; font-size:17pt; font-weight:bold;")
        frame.addWidget(self.error)
        v.addWidget(frame_error)

        self._center_card()

        # ترتیب فوکوس با کلید Tab
        self.setTabOrder(self.txt_user, self.txt_pass)
        self.setTabOrder(self.txt_pass, self.btn_login)

        # انیمیشن fade-in
        self.effect_opacity = self._fade_in()

        QTimer.singleShot(100, self.showFullScreen)

    def _style_input(self):
        return """
        QLineEdit {
            background-color: rgba(255, 255, 255, 0.7);
            border-radius: 10px;
            padding: 8px;
            border: 1px solid rgba(255,255,255,0.4);
            font-size: 12pt;
        }
        QLineEdit:focus {
            border: 1px solid #0f62fe;
            background-color: rgba(255, 255, 255, 0.9);
        }
        """

    def _center_card(self):
        screen = self.screen().geometry()
        x = (screen.width() - self.card.width()) // 2
        y = (screen.height() - self.card.height()) // 2
        self.card.move(x, y)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "bg"):
            self.bg.setGeometry(self.rect())
            self._center_card()

    def toggle_password(self):
        if self.txt_pass.echoMode() == QLineEdit.Password:
            self.txt_pass.setEchoMode(QLineEdit.Normal)
            self.btn_eye.setIcon(QIcon("icons/eye_off.png"))
        else:
            self.txt_pass.setEchoMode(QLineEdit.Password)
            self.btn_eye.setIcon(QIcon("icons/eye.png"))

    def _fade_in(self):
        anim = QPropertyAnimation(self, b"windowOpacity")
        anim.setDuration(1200)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.InOutCubic)
        anim.start()
        return anim

    def try_login(self):
        username = self.txt_user.text().strip()
        password = self.txt_pass.text().strip()
        ok, role = self.db.verify_user(username, password)
        if ok:
            self.role = role
            self.accept()
            if self.on_success:
                self.on_success(self.role)
        else:
            self.error.setText("❌ اسم المستخدم أو كلمة المرور غير صحيحة.")

    def rebuild_old_barcodes(self):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT id, title FROM books")
            all_books = c.fetchall()

            for book_id, title in all_books:
                prefix = arabic_to_latin_prefix(title)

                c.execute("SELECT id FROM copies WHERE book_id=?", (book_id,))
                copies = c.fetchall()

                for idx, (copy_id,) in enumerate(copies, start=1):
                    serial = f"{prefix}-{book_id:03d}-{idx:04d}"
                    c.execute("UPDATE copies SET serial_code=?, qr_text=? WHERE id=?",
                            (serial, serial, copy_id))

            conn.commit()