# -*- coding: utf-8 -*-
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLineEdit,
    QLabel,
    QPushButton,
    QComboBox,
    QGroupBox,
    QListView,
    QMessageBox,
    QScrollArea,
    QGridLayout,
    QFrame,
    QSizePolicy,
    QGraphicsDropShadowEffect,
    QComboBox,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor


class BooksFolderView(QWidget):

    def __init__(self, db, on_label_clicked=None):
        super().__init__()
        self.db = db

        self.on_label_clicked = on_label_clicked
        self.all_labels = []

        self._build_ui()
        self.load_books()

    # ---------------- UI ----------------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(10)

        title = QLabel("📁 الكتب")
        title.setStyleSheet("font-size:14pt; font-weight:bold; color:#0b2a66;")
        layout.addWidget(title)

        self.filter_status = QComboBox()
        self.filter_status.setView(QListView())
        self.filter_status.addItems(["الكل", "متوفر", "مباع", "مهدى", "خارج", "مفقود"])
        self.filter_status.setStyleSheet(
            """
        QComboBox {
            background: #ffffff;
            border: 2px solid #0f62fe;
            border-radius: 12px;
            padding: 8px 12px;
            font-size: 13pt;
            min-height: 44px;
        }

        QComboBox::drop-down {
            border: none;
            width: 36px;
        }

        QComboBox::down-arrow {
            image: none;
        }

        /* dropdown */
        QComboBox QAbstractItemView {
            background: #ffffff;
            border-radius: 14px;
            padding: 6px;
            outline: 0;
        }

        /* items */
        QComboBox QAbstractItemView::item {
            padding: 12px;
            border-radius: 10px;
            border: none;
        }

        /* hover */
        QComboBox QAbstractItemView::item:hover {
            background: #e8f0fe;
            border: none;
        }

        /* selected */
        QComboBox QAbstractItemView::item:selected,
        QComboBox QAbstractItemView::item:selected:!active {
            background: #0f62fe;
            color: white;
            border: none;
        }
        """
        )

        self.filter_status.currentTextChanged.connect(self.apply_filter)

        layout.addWidget(self.filter_status)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(self.scroll, 1)

        # container داخل scroll
        self.container = QWidget()
        self.container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(20)
        self.container_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        # فولدرها
        self.folders_container = QWidget()
        self.folders_layout = QGridLayout(self.folders_container)
        self.folders_layout.setSpacing(24)
        self.folders_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        # لیبل‌ها (فعلاً خالی، فاز 2)
        self.labels_container = QWidget()
        self.labels_layout = QGridLayout(self.labels_container)
        self.labels_layout.setSpacing(24)
        self.labels_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.labels_container.hide()

        self.container_layout.addWidget(self.folders_container)
        self.container_layout.addWidget(self.labels_container)

        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

    # ---------------- Helpers ----------------
    def _clear_grid(self, grid: QGridLayout):
        # پاک‌کردن امن ویجت‌های داخل grid بدون حذف خود layout
        while grid.count():
            item = grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    # ---------------- Data ----------------
    def load_books(self):
        # ✅ اینجا دیگر self.grid نداریم
        self._clear_grid(self.folders_layout)

        books = self.db.get_books()  # (id,title,author,category,copies,...)
        col_count = 6  # تعداد ستون‌های فولدرها در هر ردیف
        r = c = 0

        for book in books:
            book_id, title, author, category, copies, *rest = book

            card = self._book_card(book_id, title, copies)

            self.folders_layout.addWidget(card, r, c)
            c += 1
            if c >= col_count:
                c = 0
                r += 1

    # ---------------- UI Cards ----------------
    def _book_card(self, book_id, title, copies):
        frame = QFrame()
        frame.setFixedSize(170, 130)
        frame.setStyleSheet(
            """
            QFrame {
                background: #f9fafb;
                border: none;
                border-radius: 16px;
            }
            QFrame:hover {
                background: #eef4ff;
            }
        """
        )

        v = QVBoxLayout(frame)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(6)
        v.setAlignment(Qt.AlignCenter)

        icon = QLabel("📁")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size:32px;")
        v.addWidget(icon)

        lbl = QLabel(title)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("font-size:11pt; font-weight:bold; color:#0b2a66;")
        v.addWidget(lbl)

        cnt = QLabel(f"{copies} نسخة")
        cnt.setAlignment(Qt.AlignCenter)
        cnt.setStyleSheet("font-size:10pt; color:#555;")
        v.addWidget(cnt)

        # کلیک روی فولدر
        frame.mousePressEvent = lambda e, bid=book_id: self.open_book_labels(bid)

        return frame

    def _label_card(self, serial, status):
        frame = QFrame()
        frame.setFixedSize(160, 110)

        STATUS_COLORS = {
            "متوفر": "#e8f5e9",
            "مباع": "#ffebee",
            "مهدى": "#fffde7",
            "خارج": "#eceff1",
            "مفقود": "#fbe9e7",
        }

        color = STATUS_COLORS.get(status, "#ffffff")

        frame.setStyleSheet(
            f"""
        QFrame {{
            background:{color};
            border-radius:14px;
        }}
        QFrame:hover {{
            background:#f0f4ff;
        }}
        """
        )

        frame.setCursor(Qt.PointingHandCursor)
        frame.setToolTip(f"سيريال كامل:\n{serial}\nالحالة: {status}")

        # سایه نرم
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 40))
        frame.setGraphicsEffect(shadow)

        v = QVBoxLayout(frame)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(8)
        v.setAlignment(Qt.AlignCenter)

        lbl_serial = QLabel(serial)
        lbl_serial.setAlignment(Qt.AlignCenter)
        lbl_serial.setStyleSheet(
            """
        font-size:11pt;
        font-weight:bold;
        color:#0b2a66;
        """
        )
        v.addWidget(lbl_serial)

        lbl_status = QLabel(status)
        lbl_status.setAlignment(Qt.AlignCenter)
        lbl_status.setFixedHeight(26)
        lbl_status.setStyleSheet("font-size:10pt; color:#555;")
        v.addWidget(lbl_status)

        frame.mousePressEvent = lambda e, s=serial: self._label_clicked(s)

        self.all_labels.append({"serial": serial, "status": status, "widget": frame})

        return frame

    def _label_clicked(self, serial):
        if callable(self.on_label_clicked):
            self.on_label_clicked(serial)

    # ---------------- Phase 2 placeholder ----------------
    def open_book_labels(self, book_id):
        self.folders_container.hide()
        self.labels_container.show()

        self.all_labels.clear()

        self._clear_grid(self.labels_layout)

        copies = self.db.get_book_copies(book_id)

        col_count = 6
        r = c = 0

        # کارت برگشت
        back = self._back_card()
        self.labels_layout.addWidget(back, r, c)
        c += 1

        for cid, serial, status in copies:
            card = self._label_card(serial, status)

            self.labels_layout.addWidget(card, r, c)
            c += 1
            if c >= col_count:
                c = 0
                r += 1

    def _back_card(self):
        frame = QFrame()
        frame.setFixedSize(170, 70)
        frame.setStyleSheet(
            """
            QFrame {
                background: #ffffff;
                border: none;
                border-radius: 14px;
            }
            QFrame:hover { background: #f3f4f6; }
        """
        )
        v = QVBoxLayout(frame)
        v.setAlignment(Qt.AlignCenter)
        lbl = QLabel("⬅ رجوع")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-size:12pt; font-weight:bold; color:#111;")
        v.addWidget(lbl)

        frame.mousePressEvent = lambda e: self.back_to_folders()
        return frame

    def apply_filter(self, status):
        for item in self.all_labels:
            w = item["widget"]

            if status == "الكل":
                w.show()
            elif item["status"] == status:
                w.show()
            else:
                w.hide()

    def back_to_folders(self):
        self.labels_container.hide()
        self.filter_status.currentIndex = 0
        self.folders_container.show()


class ScanPage(QWidget):
    def __init__(self, db, print_manager, dashboard_refresh_cb=None):
        super().__init__()
        self.db = db
        self.print_manager = print_manager
        self.dashboard_refresh = dashboard_refresh_cb
        self.copy_id = None
        self._last_serial = None
        self.current_book_id = None
        self.labels_container = None

        self.init_ui()
        self._reset_view()

    # ---------------- UI ----------------
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        # ----------------------- input -----------------------
        self.input = QLineEdit()
        self.input.setPlaceholderText("امسح السيريال هنا")
        self.input.setAlignment(Qt.AlignCenter)
        self.input.setStyleSheet(
            """
            QLineEdit {
                font-size: 16pt;
                padding: 12px;
                border: 2px solid #0b2a66;
                border-radius: 10px;
            }
        """
        )
        self.input.returnPressed.connect(self.lookup)
        layout.addWidget(self.input)

        # ----------------------- info box -----------------------
        box = QGroupBox("معلومات النسخة")
        box.setStyleSheet("font-size: 14pt; font-weight: bold;")
        info_layout = QVBoxLayout()
        info_layout.setAlignment(Qt.AlignRight)

        def make_label():
            lbl = QLabel("-")
            lbl.setAlignment(Qt.AlignRight)
            lbl.setStyleSheet("font-size: 13pt; margin: 4px; color: #0b2a66;")
            return lbl

        self.lbl_title = make_label()
        self.lbl_serial = make_label()
        self.lbl_status = make_label()
        self.lbl_last = make_label()

        info_layout.addWidget(self.lbl_title)
        info_layout.addWidget(self.lbl_serial)
        info_layout.addWidget(self.lbl_status)
        info_layout.addWidget(self.lbl_last)

        box.setLayout(info_layout)
        layout.addWidget(box)

        # ----------------------- change status -----------------------
        self.cmb_status = QComboBox()
        self.cmb_status.addItems(["متوفر", "مباع", "مهدى", "خارج", "مفقود"])
        self.cmb_status.setStyleSheet(
            """
            QComboBox {
                font-size: 14pt;
                padding: 8px;
            }
        """
        )

        self.btn_change = QPushButton("تحديث الحالة")
        self.btn_change.setStyleSheet(
            """
            QPushButton {
                background-color: #0f62fe;
                color: white;
                padding: 12px;
                border-radius: 10px;
                font-size: 14pt;
            }
            QPushButton:hover {
                background-color: #0043ce;
            }
            QPushButton:disabled {
                background-color: #cbd5e1;
                color: #64748b;
            }
        """
        )
        self.btn_change.clicked.connect(self.update_status)

        layout.addWidget(self.cmb_status)
        layout.addWidget(self.btn_change)
        # ---------------- Folder View (Phase 1) ----------------
        self.books_view = BooksFolderView(
            self.db, on_label_clicked=self.fill_serial_input
        )
        layout.addWidget(self.books_view, 1)

    # ---------------- Helpers ----------------
    def _reset_view(self):
        self.copy_id = None
        self._last_serial = None
        self.lbl_title.setText("-")
        self.lbl_serial.setText("-")
        self.lbl_status.setText("-")
        self.lbl_last.setText("-")
        self.btn_change.setEnabled(False)

    def _focus_for_next_scan(self):
        self.input.setFocus()
        self.input.selectAll()

    def fill_serial_input(self, serial):
        self.input.setText(serial)
        self.input.setFocus()
        self.lookup()  # اگر خواستی اتومات اسکن هم انجام شود

    def open_book(self, book_id):
        self.books_view.open_book_labels(book_id)

    # ---------------- اسکن ----------------
    def lookup(self):
        serial = self.input.text().strip()
        if not serial:
            self._reset_view()
            self._focus_for_next_scan()
            return

        rec = self.db.get_copy_by_serial(serial)
        if not rec:
            self._reset_view()
            QMessageBox.warning(self, "غير موجود", "لا توجد نسخة بهذا السيريال.")
            self._focus_for_next_scan()
            return

        cid, book_id, serial_code, status, qr, created, last = rec
        self.copy_id = cid
        self._last_serial = serial_code

        info = self.db.get_book_info(book_id)

        self.lbl_title.setText(info.get("title", "-"))
        self.lbl_serial.setText(serial_code or "-")
        self.lbl_status.setText(status or "-")
        self.lbl_last.setText(last or "-")

        # تنظیم کمبو + فعال‌سازی دکمه
        if status:
            self.cmb_status.setCurrentText(status)
        self.btn_change.setEnabled(True)

        self._focus_for_next_scan()

    # ---------------- تغییر وضعیت ----------------
    def update_status(self):
        if not self.copy_id:
            QMessageBox.warning(self, "تنبيه", "يرجى مسح السيريال أولاً.")
            self._focus_for_next_scan()
            return

        st = self.cmb_status.currentText()

        try:
            self.db.update_copy_status(self.copy_id, st, f"تغيير حالة إلى {st}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر تحديث الحالة:\n{e}")
            return

        QMessageBox.information(self, "تم", "تم تحديث الحالة")

        # رفرش اطلاعات همان سریال (برای last_update)
        if self._last_serial:
            self.input.setText(self._last_serial)
            self.lookup()

        if callable(self.dashboard_refresh):
            self.dashboard_refresh()
