# -*- coding: utf-8 -*-
from PyQt5.QtCore import (
    Qt,
    QPoint,
    QMargins,
    QPropertyAnimation,
    QEasingCurve,
    QRect,
    QTimer,
)
from PyQt5.QtGui import QPixmap, QFont, QColor, QCursor, QPainter, QPen, QBrush
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QGraphicsDropShadowEffect,
    QStyledItemDelegate,
    QAbstractItemView,
)

try:
    from PyQt5.QtChart import QChart, QChartView, QPieSeries, QPieSlice, QLegend

    HAS_CHART = True
except ImportError:
    HAS_CHART = False


class PaddingDelegate(QStyledItemDelegate):
    def __init__(self, pad_x=14, pad_y=10, parent=None):
        super().__init__(parent)
        self.pad_x = pad_x
        self.pad_y = pad_y

    def paint(self, painter: QPainter, option, index):
        # make a copy of the option and shrink rect to simulate padding
        opt = option
        opt.rect = QRect(
            option.rect.x() + self.pad_x,
            option.rect.y() + self.pad_y,
            option.rect.width() - (self.pad_x * 2),
            option.rect.height() - (self.pad_y * 2),
        )
        super().paint(painter, opt, index)


class DashboardPage(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.value_labels = {}
        self.slice_items = []
        self.chart_view = None
        self.active_slice = None  # ← مهم برای کنترل Hover

        self.build_ui()
        self.refresh_dashboard()

    def sync_fake_header_with_table(self):
        if not getattr(self, "table", None) or not getattr(
            self, "fake_header_labels", None
        ):
            return

        # 1) عرض هر ستون دقیقاً مثل خود جدول
        for i, lbl in enumerate(self.fake_header_labels):
            w = self.table.columnWidth(i)
            lbl.setFixedWidth(w)

        # 2) اگر قاب هدر فیک (container) داری، عرضش دقیقاً مثل viewport جدول بشه
        if hasattr(self, "fake_header_container") and self.fake_header_container:
            self.fake_header_container.setFixedWidth(self.table.viewport().width())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self.sync_fake_header_with_table)

    # ---------------------------------------------------
    # ساخت کارت‌ها
    # ---------------------------------------------------
    def build_card(self, title, value, icon_path):
        card = QFrame()
        card.setFixedHeight(150)
        card.setStyleSheet(
            """
            background: rgba(255,255,255,0.95);
            border-radius: 18px;
        """
        )

        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(6)

        icon = QLabel()
        icon.setPixmap(
            QPixmap(icon_path).scaled(
                54, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        )
        icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon)

        lbl_title = QLabel(title)
        lbl_title.setAlignment(Qt.AlignCenter)
        lbl_title.setStyleSheet("font-size:13pt; font-weight:bold; color:#1e293b;")
        layout.addWidget(lbl_title)

        lbl_val = QLabel(str(value))
        lbl_val.setAlignment(Qt.AlignCenter)
        lbl_val.setStyleSheet("font-size:24pt; font-weight:900; color:#0f172a;")
        layout.addWidget(lbl_val)

        return card, lbl_val

    # ---------------------------------------------------
    # ساخت چارت دونات
    # ---------------------------------------------------
    def create_donut_chart(self, stats):
        if not HAS_CHART or not self.chart_view:
            return

        chart = QChart()
        chart.setBackgroundVisible(False)
        chart.setPlotAreaBackgroundVisible(False)
        chart.setMargins(QMargins(0, 0, 0, 0))

        # Legend
        chart.legend().setVisible(True)
        chart.legend().setAlignment(Qt.AlignBottom)
        chart.legend().setBackgroundVisible(False)
        chart.legend().setLabelColor(QColor("#334155"))
        chart.legend().setFont(QFont("Adobe Arabic", 13, QFont.Bold))
        chart.legend().setMarkerShape(QLegend.MarkerShapeCircle)

        # سایه زیبا
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setXOffset(0)
        shadow.setYOffset(10)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.chart_view.setGraphicsEffect(shadow)

        chart.setAnimationOptions(QChart.AllAnimations)
        chart.setAnimationDuration(800)

        series = QPieSeries()
        series.setHoleSize(0.52)
        series.setPieSize(0.8)

        slices_data = [
            ("متوفر", stats["available"], QColor("#10b981")),
            ("مباع", stats["sold"], QColor("#2b1eee")),
            ("مهدى", stats["gifted"], QColor("#8b5cf6")),
            ("خارج", stats["out"], QColor("#f59e0b")),
            ("مفقود", stats["lost"], QColor("#dc2626")),
        ]

        total = sum(v for _, v, _ in slices_data if v > 0)
        self.slice_items = []
        self.active_slice = None

        for name, value, base_color in slices_data:
            if value <= 0:
                continue

            s = series.append(name, value)
            s.setBrush(base_color)
            s.setBorderColor(QColor(255, 255, 255, 40))
            s.setBorderWidth(2)

            percent = (value / total) * 100 if total > 0 else 0
            s.setLabel(f"{name}\n{percent:.1f}%")
            s.setLabelVisible(False)  # ← فقط هنگام Hover

            s.setLabelPosition(QPieSlice.LabelInsideHorizontal)
            s.setLabelColor(QColor("white"))
            s.setLabelFont(QFont("Adobe Arabic", 13, QFont.Bold))

            s.setProperty("original_color", base_color)
            s.setProperty("value", value)

            # انیمیشن‌های Hover
            def on_hover(hovered, slice=s):
                if hovered:
                    # ریست همه Slice های دیگر
                    for sl in self.slice_items:
                        sl.setExploded(False)
                        sl.setLabelVisible(False)
                        sl.setBrush(sl.property("original_color"))

                    # Slice فعال
                    slice.setExploded(True)
                    slice.setExplodeDistanceFactor(0.15)

                    # رنگ روشن‌تر
                    slice.setBrush(
                        QBrush(slice.property("original_color").lighter(140))
                    )

                    # متن داخل Slice
                    slice.setLabelVisible(True)
                    self.active_slice = slice
                else:
                    # بازگشت به حالت عادی
                    slice.setExploded(False)
                    slice.setLabelVisible(False)
                    slice.setBrush(slice.property("original_color"))

            s.hovered.connect(on_hover)
            self.slice_items.append(s)

        chart.addSeries(series)
        self.chart_view.setChart(chart)
        self.chart_view.setRenderHint(QPainter.Antialiasing)

    # ---------------------------------------------------
    # UI ساخت
    # ---------------------------------------------------
    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(25)

        title = QLabel("لوحة التحكم الرئيسية")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:28pt; font-weight:bold; color:#0f172a;")
        layout.addWidget(title)

        # کارت‌ها
        row = QHBoxLayout()
        row.setSpacing(20)

        cards = [
            ("إجمالي الكتب", "total_books", "icons/books_title.png"),
            ("إجمالي النسخ", "real_copies", "icons/copies.png"),
            ("متوفر", "available", "icons/available.png"),
            ("مباع", "sold", "icons/sold.png"),
            ("مهدى", "gifted", "icons/gift.png"),
            ("خارج", "out", "icons/out.png"),
            ("مفقود", "lost", "icons/lost.png"),
        ]

        for title, key, icon in cards:
            card, lbl = self.build_card(title, 0, icon)
            row.addWidget(card)
            self.value_labels[key] = lbl

        layout.addLayout(row)

        # چارت + جدول
        bottom = QHBoxLayout()
        bottom.setSpacing(25)

        # چارت
        if HAS_CHART:
            chart_container = QFrame()
            chart_container.setStyleSheet("background: transparent;")
            chart_container.setMinimumHeight(440)

            chart_layout = QVBoxLayout(chart_container)
            chart_layout.setContentsMargins(10, 20, 10, 40)

            chart_title = QLabel("توزيع حالة النسخ")
            chart_title.setAlignment(Qt.AlignCenter)
            chart_title.setStyleSheet(
                "font-size:18pt; font-weight:bold; color:#1e293b;"
            )
            chart_layout.addWidget(chart_title)

            self.chart_view = QChartView()
            self.chart_view.setStyleSheet("background: transparent; border: none;")
            chart_layout.addWidget(self.chart_view, 1)

            bottom.addWidget(chart_container, 2)

        # ─────────────────────────────
        # جدول آخرین کتاب‌ها — Card Style
        # ─────────────────────────────
        # ─────────────────────────────
        # جدول آخرین کتاب‌ها — Card Style با هدر حرفه‌ای
        # ─────────────────────────────

        # ---------------- Box: Last Added Books ----------------
        table_box = QFrame()
        table_box.setMinimumHeight(460)
        table_box.setStyleSheet(
            """
        QFrame {
    background: #ffffff;
    border-radius: 22px;
    border: 1px solid #e2e8f0;
        }
        """
        )

        tbl_layout = QVBoxLayout(table_box)
        tbl_layout.setContentsMargins(25, 25, 25, 25)
        tbl_layout.setSpacing(18)

        # title
        tbl_title = QLabel("آخر ٨ كتب مضافة")
        tbl_title.setAlignment(Qt.AlignCenter)
        tbl_title.setStyleSheet(
            """
        QLabel {
            font-size: 20pt;
            font-weight: 700;
            color: #1e293b;
        }
        """
        )
        tbl_layout.addWidget(tbl_title)
        tbl_layout.addSpacing(14)

        # ───────── Fake Header (Final Clean Version) ─────────
        header_box = QFrame()
        header_box.setFixedHeight(64)
        header_box.setStyleSheet(
            """
        QFrame {
    background-color: #f1f5f9;
    border-radius: 20px;
        }
        """
        )

        header_layout = QHBoxLayout(header_box)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(0)

        def header_label(text, align=Qt.AlignCenter):
            lbl = QLabel(text)
            lbl.setAlignment(align)
            lbl.setStyleSheet(
                """
        font-size: 15pt;
        font-weight: bold;
        color: #334155;
        border: none;
            """
            )
            return lbl

        self.fake_header_labels = []

        lbl_title = header_label("العنوان")
        lbl_author = header_label("المؤلف")
        lbl_date = header_label("التاريخ")

        self.fake_header_labels.extend([lbl_title, lbl_author, lbl_date])

        header_layout.addWidget(lbl_title)
        header_layout.addWidget(lbl_author)
        header_layout.addWidget(lbl_date)

        tbl_layout.addWidget(header_box)
        tbl_layout.addSpacing(10)

        # table
        self.table = QTableWidget(0, 3)
        self.table.horizontalHeader().setVisible(False)
        self.table.setColumnCount(3)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setFrameShape(QFrame.NoFrame)

        # important for hover
        self.table.setMouseTracking(True)

        # remove dotted focus outline completely
        self.table.setFocusPolicy(Qt.NoFocus)

        # nicer selection behavior (optional)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)

        # header sizing
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setFixedHeight(56)

        # ✅ header style (reliable)
        header.setStyleSheet(
            """
        QHeaderView {
            background: transparent;
        }
        QHeaderView::section {
            background: #f1f5f9;
            color: #334155;
            font-size: 15pt;
            font-weight: bold;
            padding: 14px 10px;
            border: none;
        }
        """
        )

        # ✅ table + rows style (reliable)
        self.table.setStyleSheet(
            """
QTableWidget {
    background: transparent;
    border: none;
    font-size: 14pt;
    color: #1e293b;
}

QTableWidget::item {
    padding: 18px;
    border-bottom: 1px solid #e2e8f0;
}

QTableWidget::item:hover {
    background: #f8fafc;
}

QTableWidget::item:selected {
    background: #e0f2fe;
}
"""
        )

        # ✅ instead of padding (Qt often ignores it), use row height + delegate padding
        self.table.setItemDelegate(
            PaddingDelegate(pad_x=10, pad_y=6, parent=self.table)
        )
        self.table.verticalHeader().setDefaultSectionSize(54)

        tbl_layout.addWidget(self.table)

        # اضافه کردن جدول به ستون راست بخش پایین
        bottom.addWidget(table_box, 1)

        # ───────── تقسیم فضای پایین چارت و جدول 50/50 ─────────
        bottom.setStretch(0, 1)  # چارت
        bottom.setStretch(1, 1)  # جدول

        layout.addLayout(bottom)

        hdr = self.table.horizontalHeader()

        hdr.sectionResized.connect(
            lambda *_: QTimer.singleShot(0, self.sync_fake_header_with_table)
        )
        hdr.geometriesChanged.connect(
            lambda: QTimer.singleShot(0, self.sync_fake_header_with_table)
        )

        self.table.horizontalScrollBar().valueChanged.connect(
            lambda *_: QTimer.singleShot(0, self.sync_fake_header_with_table)
        )

    # ---------------------------------------------------
    # بروزرسانی داشبورد
    # ---------------------------------------------------
    def refresh_dashboard(self):
        stats = self.db.stats_overview()

        for key, lbl in self.value_labels.items():
            lbl.setText(f"{stats.get(key, 0):,}")

        books = self.db.last_added_books(8)
        self.table.setRowCount(len(books))

        QTimer.singleShot(0, self.sync_fake_header_with_table)

        for r, (title, author, date) in enumerate(books):
            for c, val in enumerate([title, author or "—", date[:10]]):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)

        if HAS_CHART:
            self.create_donut_chart(stats)
