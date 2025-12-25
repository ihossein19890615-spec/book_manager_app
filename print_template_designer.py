# # -*- coding: utf-8 -*-
# import os
# import json
# from PyQt5.QtGui import QPixmap, QPainter, QColor
# from PyQt5.QtCore import Qt, QPoint
# from PyQt5.QtWidgets import (
#     QWidget,
#     QLabel,
#     QPushButton,
#     QVBoxLayout,
#     QHBoxLayout,
#     QFileDialog,
#     QSpinBox,
#     QLineEdit,
#     QFrame,
#     QMessageBox,
#     QScrollArea,
#     QGraphicsDropShadowEffect,
# )
# from PIL import Image, ImageDraw, ImageFont
# import qrcode
# from barcode import Code128
# from barcode.writer import ImageWriter

# # ============================================================
# FONT_PATH = "fonts/NotoKufiArabic-Regular.ttf"
# TEMP_DIR = "temps"
# if not os.path.exists(TEMP_DIR):
#     os.makedirs(TEMP_DIR)


# # ============================================================
# class Draggable(QLabel):
#     def __init__(self, name, callback, parent=None):
#         super().__init__(parent)
#         self.name = name
#         self.callback = callback
#         self.setMouseTracking(True)
#         self.offset = QPoint()
#         self.dragging = False

#         self.setStyleSheet(
#             """
#             background: rgba(96,165,250,0.35);
#             border: 3px dashed #60a5fa;
#             border-radius: 12px;
#             color: white;
#             padding: 10px;
#             font-weight: bold;
#             font-size: 14px;
#             min-width: 60px;
#             min-height: 40px;
#         """
#         )
#         self.setAlignment(Qt.AlignCenter)

#     def mousePressEvent(self, event):
#         if event.button() == Qt.LeftButton:
#             self.dragging = True
#             self.offset = event.pos()
#             self.raise_()
#             event.accept()

#     def mouseMoveEvent(self, event):
#         if self.dragging:
#             new_pos = self.mapToParent(event.pos() - self.offset)
#             new_pos.setX(max(0, min(new_pos.x(), 560 - self.width())))
#             new_pos.setY(max(0, min(new_pos.y(), 560 - self.height())))
#             self.move(new_pos)
#             self.callback(self.name, new_pos.x(), new_pos.y())

#     def mouseReleaseEvent(self, event):
#         if event.button() == Qt.LeftButton:
#             self.dragging = False


# # ============================================================
# class PrintTemplateDesigner(QWidget):
#     FRAME_SIZE = 560
#     DPI_FACTOR = 8

#     def __init__(self, db):
#         super().__init__()
#         self.db = db
#         self.width_mm = 50
#         self.height_mm = 70
#         self.label_w_px = self.width_mm * self.DPI_FACTOR
#         self.label_h_px = self.height_mm * self.DPI_FACTOR
#         self.scale = 1.0
#         self.offset_x = self.offset_y = 0
#         self.preview_path = os.path.join(TEMP_DIR, "preview_real.png")

#         try:
#             self.pil_font = ImageFont.truetype(FONT_PATH, 28)
#         except:
#             self.pil_font = ImageFont.load_default()

#         self.elements = {
#             "text": {"x": 40, "y": 40, "text": "عنوان النموذج", "rot": 0},
#             "logo": {"x": 40, "y": 100, "path": "", "rot": 0, "w": 120, "h": 120},
#             "qr": {"x": 60, "y": 350, "size": 120, "rot": 0},
#             "bar": {"x": 300, "y": 100, "h": 80, "rot": 0, "w": 260},
#         }

#         self.txt_logo = QLineEdit(self)
#         self.txt_logo.setPlaceholderText("اختیار اللوغو")
#         self.txt_logo.setReadOnly(True)

#         self.build_ui()
#         self.update_overlay_positions()
#         self.refresh_preview()

#     # ============================================================
#     # build_ui — MODE C (Figma / Canva Style)
#     # ============================================================
#     def build_ui(self):
#         self.setLayoutDirection(Qt.RightToLeft)
#         self.setWindowTitle("مصمم قوالب الليبل")
#         self.resize(1600, 1000)

#         self.setStyleSheet(
#             """
#             QWidget { background: #0f172a; color: #e2e8f0; font-family: Tahoma, Arial; }
#             QFrame#preview_frame { background: white; border-radius: 24px; border: 5px solid #334155; }
#             QSpinBox, QLineEdit { background: #1e293b; border: 2px solid #475569; border-radius: 12px; padding: 10px; color: white; }
#             QSpinBox:focus, QLineEdit:focus { border: 2px solid #60a5fa; }
#             QPushButton { background: #3b82f6; color: white; border: none; border-radius: 16px; padding: 18px; font-weight: bold; }
#             QPushButton:hover { background: #60a5fa; }
#             QPushButton#save { background: #10b981; }
#             QPushButton#print { background: #f59e0b; font-size: 18px; padding: 22px; }
#         """
#         )

#         root = QHBoxLayout(self)
#         root.setContentsMargins(20, 20, 20, 20)
#         root.setSpacing(30)

#         # ====================== معاينة ======================
#         prev_col = QVBoxLayout()
#         prev_col.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

#         title_lbl = QLabel("پیش‌نمایش لیبل")
#         title_lbl.setStyleSheet(
#             "font-size: 26px; font-weight: bold; color: #60a5fa; margin: 15px;"
#         )
#         title_lbl.setAlignment(Qt.AlignCenter)
#         prev_col.addWidget(title_lbl)

#         self.preview_frame = QFrame()
#         self.preview_frame.setFixedSize(560, 560)
#         self.preview_frame.setObjectName("preview_frame")

#         shadow = QGraphicsDropShadowEffect(
#             blurRadius=40, yOffset=15, color=QColor(0, 0, 0, 180)
#         )
#         self.preview_frame.setGraphicsEffect(shadow)

#         self.canvas = QLabel(self.preview_frame)
#         self.canvas.setGeometry(0, 0, 560, 560)
#         self.canvas.setAlignment(Qt.AlignCenter)

#         # overlay برای Drag & Move (بالای canvas)
#         self.overlay = QWidget(self.preview_frame)
#         self.overlay.setGeometry(0, 0, 560, 560)
#         self.overlay.setStyleSheet("background: transparent;")
#         self.overlay.raise_()

#         prev_col.addWidget(self.preview_frame, alignment=Qt.AlignHCenter)
#         root.addLayout(prev_col, stretch=4)

#         # پنل تنظیمات
#         scroll = QScrollArea()
#         scroll.setWidgetResizable(True)
#         scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

#         panel = QWidget()
#         panel_layout = QVBoxLayout(panel)
#         panel_layout.setSpacing(18)
#         panel_layout.setContentsMargins(20, 20, 20, 40)
#         panel.setLayout(panel_layout)

#         def card(title):
#             f = QFrame(
#                 styleSheet="background: #1e293b; border-radius: 18px; border: 1px solid #334155; margin: 6px;"
#             )
#             box = QVBoxLayout(f)
#             box.setContentsMargins(16, 16, 16, 16)  # درست
#             box.setSpacing(14)
#             box.addWidget(
#                 QLabel(
#                     title,
#                     styleSheet="font-size: 17px; font-weight: bold; color: #60a5fa;",
#                 )
#             )
#             return f, box

#         # کارت‌های اصلی (همه دوباره تعریف شدن!)
#         # 1. اندازه
#         c, b = card("أبعاد الملصق (مم)")
#         row = QHBoxLayout()

#         def spin(init):
#             s = QSpinBox()
#             s.setRange(20, 150)
#             s.setValue(init)
#             s.setFixedWidth(90)
#             return s

#         row.addWidget(QLabel("عرض"))
#         self.wmm = spin(50)
#         row.addWidget(self.wmm)
#         row.addWidget(QLabel("ارتفاع"))
#         self.hmm = spin(70)
#         row.addWidget(self.hmm)

#         row.addStretch()
#         b.addLayout(row)
#         panel.layout().addWidget(c)

#         # 2. عنوان
#         c, b = card("النص الرئيسي")
#         # تو build_ui():
#         self.txt_title = QLineEdit(self.elements["text"]["text"])
#         self.txt_title.setPlaceholderText("أدخل النص هنا...")
#         self.txt_title.textChanged.connect(
#             lambda text: (
#                 self.elements["text"].__setitem__("text", text),
#                 self.refresh_preview(),
#             )
#         )
#         b.addWidget(self.txt_title)
#         row = QHBoxLayout()
#         row.setSpacing(10)

#         self.tx = QSpinBox()
#         self.tx.setRange(0, 3000)
#         self.tx.setValue(self.elements["text"]["x"])
#         self.tx.setFixedWidth(90)
#         self.ty = QSpinBox()
#         self.ty.setRange(0, 3000)
#         self.ty.setValue(self.elements["text"]["y"])
#         self.ty.setFixedWidth(90)
#         self.trot = QSpinBox()
#         self.trot.setRange(0, 359)
#         self.trot.setSingleStep(90)
#         self.trot.setValue(0)
#         self.trot.setFixedWidth(90)

#         for lbl, w in [("X", self.tx), ("Y", self.ty), ("چرخش", self.trot)]:
#             row.addWidget(QLabel(lbl))
#             row.addWidget(w)
#         row.addStretch()
#         b.addLayout(row)
#         panel.layout().addWidget(c)

#         # 3. لوگو
#         c, b = card("اللوغو")
#         btn = QPushButton("اختيار اللوغو")
#         btn.clicked.connect(self.choose_logo)
#         b.addWidget(btn)
#         row = QHBoxLayout()
#         row.setSpacing(10)
#         self.lx = QSpinBox()
#         self.lx.setRange(0, 2000)
#         self.lx.setValue(self.elements["logo"]["x"])
#         self.ly = QSpinBox()
#         self.ly.setRange(0, 2000)
#         self.ly.setValue(self.elements["logo"]["y"])
#         self.lrot = QSpinBox()
#         self.lrot.setRange(0, 359)
#         self.lrot.setValue(self.elements["logo"]["rot"])
#         for label, widget in [("X", self.lx), ("Y", self.ly), ("دوران", self.lrot)]:
#             row.addWidget(QLabel(label))
#             row.addWidget(widget)
#         row.addStretch()
#         b.addLayout(row)
#         panel.layout().addWidget(c)

#         # 4. QR
#         c, b = card("رمز QR")
#         row = QHBoxLayout()
#         self.qx = QSpinBox()
#         self.qx.setRange(0, 2000)
#         self.qx.setValue(self.elements["qr"]["x"])
#         self.qy = QSpinBox()
#         self.qy.setRange(0, 2000)
#         self.qy.setValue(self.elements["qr"]["y"])
#         self.qsize = QSpinBox()
#         self.qsize.setRange(50, 500)
#         self.qsize.setValue(self.elements["qr"]["size"])
#         self.qrot = QSpinBox()
#         self.qrot.setRange(0, 359)
#         self.qrot.setValue(self.elements["qr"]["rot"])
#         for label, widget in [
#             ("X", self.qx),
#             ("Y", self.qy),
#             ("الحجم", self.qsize),
#             ("دوران", self.qrot),
#         ]:
#             row.addWidget(QLabel(label))
#             row.addWidget(widget)
#         row.addStretch()
#         b.addLayout(row)
#         panel.layout().addWidget(c)

#         # 5. بارکد
#         c, b = card("باركود 128")
#         row = QHBoxLayout()
#         self.bx = QSpinBox()
#         self.bx.setRange(0, 2000)
#         self.bx.setValue(self.elements["bar"]["x"])
#         self.by = QSpinBox()
#         self.by.setRange(0, 2000)
#         self.by.setValue(self.elements["bar"]["y"])
#         self.bw = QSpinBox()
#         self.bw.setRange(60, 800)
#         self.bw.setValue(self.elements["bar"]["w"])
#         self.bh = QSpinBox()
#         self.bh.setRange(40, 1000)
#         self.bh.setValue(self.elements["bar"]["h"])
#         self.brot = QSpinBox()
#         self.brot.setRange(0, 359)
#         self.brot.setValue(self.elements["bar"]["rot"])
#         for label, widget in [
#             ("X", self.bx),
#             ("Y", self.by),
#             ("عرض", self.bw),
#             ("ارتفاع", self.bh),
#             ("دوران", self.brot),
#         ]:
#             row.addWidget(QLabel(label))
#             row.addWidget(widget)
#         row.addStretch()
#         b.addLayout(row)
#         panel.layout().addWidget(c)

#         # دکمه‌های اصلی
#         btns = QHBoxLayout()

#         # دکمه ذخیره
#         save_btn = QPushButton("ذخیره قالب")
#         save_btn.setObjectName("save")
#         save_btn.setMinimumHeight(70)
#         save_btn.clicked.connect(self.save_template)
#         btns.addWidget(save_btn)

#         # دکمه بارگذاری
#         load_btn = QPushButton("بارگذاری قالب")
#         load_btn.setMinimumHeight(70)
#         load_btn.clicked.connect(self.load_template)
#         btns.addWidget(load_btn)

#         # دکمه چاپ
#         print_btn = QPushButton("چاپ فوری")
#         print_btn.setObjectName("print")
#         print_btn.setMinimumHeight(70)
#         print_btn.setStyleSheet(
#             """
#             QPushButton {
#                 background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f59e0b, stop:1 #d97706);
#                 font-size: 18px;
#                 font-weight: bold;
#             }
#             QPushButton:hover { background: #f97316; }
#         """
#         )
#         print_btn.clicked.connect(self.do_print)
#         btns.addWidget(print_btn)

#         panel.layout().addLayout(btns)
#         panel.layout().addStretch()

#         # اتصالات (همه!)
#         self.wmm.valueChanged.connect(self.update_label_size)
#         self.hmm.valueChanged.connect(self.update_label_size)
#         self.txt_title.textChanged.connect(self.refresh_preview)

#         # موقعیت‌ها
#         connections = [
#             (self.tx, "text", "x"),
#             (self.ty, "text", "y"),
#             (self.trot, "text", "rot"),
#             (self.lx, "logo", "x"),
#             (self.ly, "logo", "y"),
#             (self.lrot, "logo", "rot"),
#             (self.qx, "qr", "x"),
#             (self.qy, "qr", "y"),
#             (self.qsize, "qr", "size"),
#             (self.qrot, "qr", "rot"),
#             (self.bx, "bar", "x"),
#             (self.by, "bar", "y"),
#             (self.bw, "bar", "w"),
#             (self.bh, "bar", "h"),
#             (self.brot, "bar", "rot"),
#         ]
#         for spin, elem, key in connections:
#             spin.valueChanged.connect(
#                 lambda v, e=elem, k=key: (
#                     self.elements[e].__setitem__(k, v),
#                     self.refresh_preview(),
#                 )
#             )

#         # عناصر قابل کشیدن
#         drag_style = "background: rgba(96,165,250,0.25); border: 2px dashed #60a5fa; border-radius: 10px; padding: 6px; color: white; font-weight: bold;"
#         # عناصر قابل کشیدن — حتماً parent = self.overlay
#         self.drag_text = Draggable("text", self.drag_update, self.overlay)
#         self.drag_logo = Draggable("logo", self.drag_update, self.overlay)
#         self.drag_qr = Draggable("qr", self.drag_update, self.overlay)
#         self.drag_bar = Draggable("bar", self.drag_update, self.overlay)

#         # متن اولیه برای دیدن
#         self.drag_text.setText("متن")
#         self.drag_logo.setText("لوگو")
#         self.drag_qr.setText("QR")
#         self.drag_bar.setText("بارکد")
#         for d in (self.drag_text, self.drag_logo, self.drag_qr, self.drag_bar):
#             d.setStyleSheet(drag_style)

#         self.update_overlay_positions()
#         self.refresh_preview()

#     # ============================================================
#     # تحديث الدوران (Rotation)
#     # ============================================================
#     def update_rotation(self, name):
#         """This function updates the rotation of elements (text, logo, QR, and barcode)."""
#         if name == "text":
#             self.elements["text"]["rot"] = self.trot.value()
#         elif name == "logo":
#             self.elements["logo"]["rot"] = self.lrot.value()
#         elif name == "qr":
#             self.elements["qr"]["rot"] = self.qrot.value()
#         elif name == "bar":
#             self.elements["bar"]["rot"] = self.brot.value()
#         else:
#             print(f"Unknown element: {name}")

#         # Refresh the preview after updating rotation
#         self.refresh_preview()

#     # ============================================================
#     # تحديث المواقع من SpinBoxes (Updating positions from SpinBoxes)
#     # ============================================================

#     def update_pos_spin(self, name):
#         """This function updates the X and Y positions of the elements from the SpinBoxes."""
#         try:
#             if name == "text":
#                 self.elements["text"]["x"] = self.tx.value()
#                 self.elements["text"]["y"] = self.ty.value()

#             elif name == "logo":
#                 self.elements["logo"]["x"] = self.lx.value()
#                 self.elements["logo"]["y"] = self.ly.value()

#             elif name == "qr":
#                 self.elements["qr"]["x"] = self.qx.value()
#                 self.elements["qr"]["y"] = self.qy.value()

#             elif name == "bar":
#                 self.elements["bar"]["x"] = self.bx.value()
#                 self.elements["bar"]["y"] = self.by.value()

#             else:
#                 print(f"Unknown element: {name}")

#             # Refresh the preview after updating the position
#             self.refresh_preview()

#         except Exception as e:
#             print(f"Error in update_pos_spin for {name}: {e}")

#     # =========================================================
#     # UPDATE LABLE SIZE
#     # =========================================================

#     def update_label_size(self):
#         """به‌روزرسانی ابعاد لیبل در پیش‌نمایش و TSPL"""
#         try:
#             # دریافت مقادیر میلی‌متر
#             self.width_mm = int(self.wmm.value())
#             self.height_mm = int(self.hmm.value())

#             # پیکسل واقعی لیبل
#             self.label_w_px = self.width_mm * self.DPI_FACTOR
#             self.label_h_px = self.height_mm * self.DPI_FACTOR

#             # ریفرش پیش‌نمایش
#             self.refresh_preview()

#         except Exception as e:
#             print("update_label_size ERROR:", e)

#     # =========================================================
#     # Mapping: Logical (px) → Display (scaled)
#     # =========================================================

#     def logical_to_display(self, x, y):
#         return int(self.offset_x + x * self.scale), int(self.offset_y + y * self.scale)

#     def display_to_logical(self, dx, dy):
#         lx = max(0, min(self.label_w_px - 1, (dx - self.offset_x) / self.scale))
#         ly = max(0, min(self.label_h_px - 1, (dy - self.offset_y) / self.scale))
#         return int(lx), int(ly)

#     # =========================================================
#     # تحديث عند السحب Drag
#     # =========================================================

#     def drag_update(self, name, dx, dy):
#         lx, ly = self.display_to_logical(dx, dy)
#         self.elements[name]["x"] = lx
#         self.elements[name]["y"] = ly
#         mapping = {
#             "text": (self.tx, self.ty),
#             "logo": (self.lx, self.ly),
#             "qr": (self.qx, self.qy),
#             "bar": (self.bx, self.by),
#         }
#         if name in mapping:
#             sx, sy = mapping[name]
#             sx.blockSignals(True)
#             sy.blockSignals(True)
#             sx.setValue(lx)
#             sy.setValue(ly)
#             sx.blockSignals(False)
#             sy.blockSignals(False)
#         self.refresh_preview()

#     # =========================================================
#     # انتخاب لوگو
#     # =========================================================

#     def choose_logo(self):
#         path, _ = QFileDialog.getOpenFileName(
#             self, "اختیار اللوغو", "", "Images (*.png *.bmp)"
#         )
#         if not path:
#             return

#         # تبدیل PNG → BMP به صورت خودکار
#         bmp_path = self.convert_png_to_bmp_auto(path)
#         self.txt_logo.setText(bmp_path)
#         self.elements["logo"]["path"] = bmp_path

#         self.refresh_preview()

#     # =========================================================
#     # تبدیل PNG به BMP (1bit) برای چاپگرهای TSC
#     # =========================================================

#     def convert_png_to_bmp_auto(self, path: str) -> str:
#         if not path.lower().endswith(".png"):
#             return path

#         bmp = path[:-4] + ".bmp"

#         img = Image.open(path).convert("L")
#         img = img.point(lambda x: 0 if x < 128 else 255, "1")
#         img.save(bmp, "BMP")
#         return bmp

#     # =========================================================
#     # به‌روزرسانی پیش‌نمایش واقعی
#     # =========================================================

#     def refresh_preview(self):
#         if not hasattr(self, "txt_title") or not self.txt_title:
#             return

#         if not hasattr(self, "canvas") or not self.canvas:
#             return

#         if not hasattr(self, "bw") or not hasattr(self, "bh"):
#             return

#         # w = self.label_w_px
#         # h = self.label_h_px

#         # img = Image.new("RGBA", (w, h), "white")
#         # draw = ImageDraw.Draw(img)

#         # # ===== TEXT =====
#         # txt = self.elements["text"]["text"]
#         # angle = self.elements["text"]["rot"]

#         # bbox = draw.textbbox((0, 0), txt, font=self.pil_font)
#         # tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

#         # temp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
#         # ImageDraw.Draw(temp).text((0, 0), txt, font=self.pil_font, fill="black")
#         # temp = temp.rotate(angle, expand=True)

#         # img.paste(temp, (self.elements["text"]["x"], self.elements["text"]["y"]), temp)

#         # # ===== LOGO =====
#         # lp = self.elements["logo"]["path"]
#         # if lp and os.path.exists(lp):
#         #     lg = Image.open(lp).convert("RGBA")
#         #     lg = lg.resize(
#         #         (int(self.elements["logo"]["w"]), int(self.elements["logo"]["h"]))
#         #     )
#         #     lg = lg.rotate(self.elements["logo"]["rot"], expand=True)
#         #     img.paste(lg, (self.elements["logo"]["x"], self.elements["logo"]["y"]), lg)
#         #     lg.save(os.path.join(TEMP_DIR, "logo_tmp.png"))

#         # # ===== BARCODE =====
#         # # bar = Code128("1234567890", writer=ImageWriter()).render()
#         # # bar = bar.resize((self.bw.value(), self.bh.value()))
#         # # bar = bar.rotate(self.elements["bar"]["rot"], expand=True)

#         # # bar.save(os.path.join(TEMP_DIR, "bar_tmp.png"))
#         # # img.paste(bar, (self.elements["bar"]["x"], self.elements["bar"]["y"]))

#         # # ===== QR =====
#         # qr = qrcode.make("@DATA@").resize((self.qsize.value(), self.qsize.value()))
#         # qr = qr.rotate(self.elements["qr"]["rot"], expand=True)

#         # qr.save(os.path.join(TEMP_DIR, "qr_tmp.png"))
#         # img.paste(qr, (self.elements["qr"]["x"], self.elements["qr"]["y"]))

#         # # WRITE preview file
#         # img.save(self.preview_path)

#         # # ==== SCALE to FRAME ====
#         # self.scale = min(self.FRAME_SIZE / w, self.FRAME_SIZE / h)
#         # disp_w = int(w * self.scale)
#         # disp_h = int(h * self.scale)

#         # self.offset_x = (self.FRAME_SIZE - disp_w) // 2
#         # self.offset_y = (self.FRAME_SIZE - disp_h) // 2

#         # pix = QPixmap(self.preview_path).scaled(
#         #     disp_w, disp_h, Qt.KeepAspectRatio, Qt.SmoothTransformation
#         # )

#         # base = QPixmap(self.FRAME_SIZE, self.FRAME_SIZE)
#         # base.fill(Qt.white)
#         # p = QPainter(base)
#         # p.drawPixmap(self.offset_x, self.offset_y, pix)
#         # p.end()

#         # self.canvas.setPixmap(base)
#         # self.canvas.raise_()

#         # self.update_overlay_positions()

#     # =========================================================
#     # به‌روزرسانی موقعیت‌های Overlay
#     # =========================================================

#     def update_overlay_positions(self):
#         for elem, label, default_text in [
#             ("text", self.drag_text, "متن"),
#             ("logo", self.drag_logo, "لوگو"),
#             ("qr", self.drag_qr, "QR"),
#             ("bar", self.drag_bar, "بارکد"),
#         ]:
#             x, y = self.elements[elem]["x"], self.elements[elem]["y"]
#             dx, dy = self.logical_to_display(x, y)
#             label.setText(default_text)
#             label.adjustSize()
#             label.move(dx - label.width() // 2, dy - label.height() // 2)
#             label.show()
#             label.raise_()

#     # =========================================================
#     # ذخیره قالب
#     # =========================================================

#     def save_template(self):
#         data = {
#             "width_mm": self.width_mm,
#             "height_mm": self.height_mm,
#             "title": self.elements["text"]["text"],
#             "elements": self.elements,
#         }

#         file, _ = QFileDialog.getSaveFileName(self, "حفظ القالب", "", "JSON (*.json)")
#         if not file:
#             return

#         json.dump(data, open(file, "w", encoding="utf-8"), ensure_ascii=False, indent=4)

#         QMessageBox.information(self, "تم", "✔ تم حفظ القالب بنجاح.")

#     # =========================================================
#     # بارگذاری قالب
#     # =========================================================

#     def load_template(self):
#         file, _ = QFileDialog.getOpenFileName(self, "تحميل القالب", "", "JSON (*.json)")
#         if not file:
#             return

#         data = json.load(open(file, "r", encoding="utf-8"))

#         self.width_mm = data["width_mm"]
#         self.height_mm = data["height_mm"]
#         self.txt_title.setText(data["title"])
#         self.elements = data["elements"]

#         self.refresh_preview()

#         QMessageBox.information(self, "تم", "✔ تم تحميل القالب بنجاح.")

#     # =========================================================
#     # ایجاد TSPL برای چاپ
#     # =========================================================

#     def tspl(self):

#         # دوران متن در TSPL فقط 0، 90، 180، 270 را می‌پذیرد
#         t_rot = self.elements["text"]["rot"] % 360
#         if t_rot not in [0, 90, 180, 270]:
#             t_rot = 0

#         # دوران بارکود 128 در TSPL
#         bar_angle = self.elements["bar"]["rot"] % 360
#         bar_rot = (bar_angle // 90) % 4  # 0 → 0, 90 → 1, 180 → 2, 270 → 3

#         return f"""
# SIZE {self.width_mm} mm, {self.height_mm} mm
# GAP 2 mm, 0
# CLS

# TEXT {self.elements['text']['x']},{self.elements['text']['y']},"0",{t_rot},1,1,"{self.txt_title.text()}"

# PUTBMP {self.elements['logo']['x']},{self.elements['logo']['y']},"{self.elements['logo']['path']}"

# BARCODE {self.elements['bar']['x']},{self.elements['bar']['y']},"128",{self.elements['bar']['h']},1,{bar_rot},2,5,"@DATA@"

# QRCODE {self.elements['qr']['x']},{self.elements['qr']['y']},L,7,A,{self.elements['qr']['rot']},"@DATA@"

# PRINT 1
# """

#     # =========================================================
#     # چاپ از طریق USB
#     # =========================================================

#     def do_print(self):
#         tspl_text = self.tspl()
#         self.print_tspl(tspl_text)
#         QMessageBox.information(self, "تم", "✔ تمت الطباعة بنجاح.")

#     # =========================================================
#     # انجام چاپ از طریق win32print
#     # =========================================================

#     def print_tspl(self, tspl_data: str):
#         try:
#             import win32print
#         except ImportError:
#             QMessageBox.warning(self, "خطأ", "مكتبة win32print غير مثبتة.")
#             return

#         printers = win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL)
#         target = None

#         # جستجو برای چاپگرهای TSC
#         for _, _, name, _ in printers:
#             if "TSC" in name.upper():
#                 target = name
#                 break

#         if not target:
#             QMessageBox.warning(self, "خطأ", "لا توجد طابعة TSC متصلة.")
#             return

#         h = win32print.OpenPrinter(target)
#         win32print.StartDocPrinter(h, 1, ("TSPL LABEL", None, "RAW"))
#         win32print.StartPagePrinter(h)
#         win32print.WritePrinter(h, tspl_data.encode("utf-8"))
#         win32print.EndPagePrinter(h)
#         win32print.EndDocPrinter(h)
#         win32print.ClosePrinter(h)

#         print("✔ تم إرسال أمر الطباعة إلى:", target)
