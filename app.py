# -*- coding: utf-8 -*-
import sys, os, json

os.environ["QT_LOGGING_RULES"] = "qt.qpa.fonts=false"

from PyQt5.QtCore import (
    Qt,
    QPropertyAnimation,
    QEasingCurve,
    QSize,
    QParallelAnimationGroup,
    QTimer,
)
from PyQt5.QtGui import QFont, QIcon, QColor, QFontDatabase, QPalette
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QPushButton,
    QLabel,
    QStackedWidget,
    QGraphicsDropShadowEffect,
    QStackedLayout,
    QMessageBox,
)

from db_manager import Database
from dashboard_page import DashboardPage
from books_page import BooksPage
from codes_page import CodesPage
from scan_page import ScanPage
from settings_page import SettingsPage
from archive_page import ArchivePage  # اگر نیست مشکلی ایجاد نمی‌کند تا زمانی که i=6 نروی
from login_glass import GlassLogin
from template_designer_page import TemplateDesignerPage
from printing.print_manager import PrintManager


import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

# PrintLabelsPage اختیاری
try:
    from print_labels_page import PrintLabelsPage

    HAS_PRINT = True
except Exception:
    HAS_PRINT = False
    PrintLabelsPage = None


# ------------------ App Setup (RTL + Font + Theme) ------------------
def setup_app(app: QApplication):
    app.setLayoutDirection(Qt.RightToLeft)

    # Font (Adobe Arabic embedded if available)
    font = QFont("Adobe Arabic", 16)
    fid = QFontDatabase.addApplicationFont("fonts/AdobeArabic-Regular.ttf")
    if fid != -1:
        fams = QFontDatabase.applicationFontFamilies(fid)
        if fams:
            font = QFont(fams[0], 16)
    app.setFont(font)

    # Optional theme from settings.json
    theme = "افتراضي"
    try:
        if os.path.exists("settings.json"):
            with open("settings.json", "r", encoding="utf-8") as f:
                cfg = json.load(f)
                theme = cfg.get("theme", "افتراضي")
    except:
        pass

    if theme == "غامق":
        pal = QPalette()
        pal.setColor(QPalette.Window, QColor(20, 20, 35))
        pal.setColor(QPalette.Base, QColor(30, 30, 45))
        pal.setColor(QPalette.AlternateBase, QColor(36, 36, 58))
        pal.setColor(QPalette.Text, Qt.white)
        pal.setColor(QPalette.WindowText, Qt.white)
        pal.setColor(QPalette.Button, QColor(40, 55, 99))
        pal.setColor(QPalette.ButtonText, Qt.white)
        pal.setColor(QPalette.Highlight, QColor(15, 98, 254))
        pal.setColor(QPalette.HighlightedText, Qt.white)
        app.setPalette(pal)
    elif theme == "فاتح":
        pal = QPalette()
        pal.setColor(QPalette.Window, QColor(245, 248, 255))
        pal.setColor(QPalette.Base, Qt.white)
        pal.setColor(QPalette.Text, QColor(30, 33, 38))
        app.setPalette(pal)


# ------------------ Custom Title Bar ------------------
class TitleBar(QWidget):
    def __init__(self, parent=None, toggle_func=None):
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setStyleSheet(
            """
            QWidget#TitleBar { background-color:#0f62fe; border-top-left-radius:18px; border-top-right-radius:18px; }
            QPushButton { background-color:rgba(255,255,255,0.15); border:1px solid rgba(255,255,255,0.25); border-radius:8px; padding:6px; }
            QPushButton:hover { background-color:rgba(255,255,255,0.35); }
            QLabel#TitleText { color:#fff; font-size:16pt; font-weight:bold; }
        """
        )

        icon_menu = QIcon("icons/menu.png")
        icon_min = QIcon("icons/minimize.png")
        icon_close = QIcon("icons/close.png")
        icon_app = QIcon("icons/app.png")

        self.btn_toggle = QPushButton()
        self.btn_toggle.setIcon(icon_menu)
        self.btn_toggle.setIconSize(QSize(22, 22))
        self.btn_toggle.setFixedSize(42, 42)
        if toggle_func:
            self.btn_toggle.clicked.connect(toggle_func)

        self.lbl_icon = QLabel()
        self.lbl_icon.setPixmap(icon_app.pixmap(26, 26))
        self.lbl_title = QLabel("نظام إدارة الكتب")
        self.lbl_title.setObjectName("TitleText")

        self.btn_min = QPushButton()
        self.btn_min.setIcon(icon_min)
        self.btn_min.setIconSize(QSize(20, 20))
        self.btn_min.setFixedSize(42, 42)
        self.btn_min.clicked.connect(lambda: self.window().showMinimized())

        self.btn_close = QPushButton()
        self.btn_close.setIcon(icon_close)
        self.btn_close.setIconSize(QSize(20, 20))
        self.btn_close.setFixedSize(42, 42)
        self.btn_close.clicked.connect(lambda: self.window().close())

        self.lbl_user = QLabel("👤 المستخدم: غير معروف")
        self.lbl_user.setStyleSheet("color:black; font-weight:bold; font-size:12pt;")
        self.lbl_user.setAlignment(Qt.AlignCenter)

        self.btn_logout = QPushButton("تسجيل الخروج")
        self.btn_logout.setStyleSheet(
            """
            QPushButton { background-color: rgba(255,255,255,0.15); color:red; border-radius:6px; padding:4px 10px; }
            QPushButton:hover { background-color: rgba(255,0,0,0.3); color:white; }
        """
        )

        h = QHBoxLayout(self)
        h.setContentsMargins(10, 6, 10, 6)
        h.setSpacing(10)
        h.addWidget(self.btn_toggle)
        h.addWidget(self.lbl_icon)
        h.addWidget(self.lbl_title, 1)
        h.addWidget(self.lbl_user)
        h.addWidget(self.btn_logout)
        h.addWidget(self.btn_min)
        h.addWidget(self.btn_close)

    # Dragging (optional)
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPos()

    def mouseMoveEvent(self, e):
        if hasattr(self, "_drag"):
            d = e.globalPos() - self._drag
            self.window().move(self.window().pos() + d)
            self._drag = e.globalPos()

    def mouseReleaseEvent(self, e):
        if hasattr(self, "_drag"):
            delattr(self, "_drag")


# ------------------ Main Window ------------------
class MainWindow(QMainWindow):
    def __init__(self, db: Database, user_role: str = "user"):
        super().__init__()
        self.db = db
        self.user_role = (user_role or "user").lower()
        self.print_manager = PrintManager(self.db)

        # Frameless + FullScreen + No-Resize (enforced)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._lock_fullscreen()

        # -------- Card (white) with shadow --------
        card = QFrame()
        card.setStyleSheet("background:white; border-radius:18px;")
        card_l = QVBoxLayout(card)
        card_l.setContentsMargins(0, 0, 0, 0)
        card_l.setSpacing(0)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(35)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 55))
        card.setGraphicsEffect(shadow)

        self.titlebar = TitleBar(self, self.toggle_sidebar)
        self.titlebar.btn_logout.clicked.connect(self.logout_user)
        self.titlebar.lbl_user.setText(f"{self.db.current_user} 👤")
        card_l.addWidget(self.titlebar)

        # Body (sidebar + pages)
        body = QWidget()
        h = QHBoxLayout(body)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        self.sidebar = self.build_sidebar()
        h.addWidget(self.sidebar)

        self.stack = QStackedWidget()

        # Pages
        self.page_dashboard = DashboardPage(self.db)  # 0
        # self.db.rebuild_all_old_serials()
        self.page_books = BooksPage(
            self.db,
            self.print_manager,
            dashboard_refresh_cb=self.page_dashboard.refresh_dashboard,
        )  # 1
        self.page_codes = CodesPage(self.db, self.print_manager)  # 2
        self.page_scan = ScanPage(
            self.db,
            self.print_manager,
            dashboard_refresh_cb=self.page_dashboard.refresh_dashboard,
        )  # 3
        self.page_print = PrintLabelsPage(self.db) if HAS_PRINT else QWidget()  # 4
        self.page_settings = SettingsPage(self.db)  # 5
        self.page_template = TemplateDesignerPage()

        # Archive page only for admin
        self._has_archive = self.user_role == "admin"
        if self._has_archive:
            # نقش را از دیتابیس بخوانیم (بدون نیاز به متد اضافی)
            self.page_archive = ArchivePage(
                self.db, self.db.current_user, user_role=self.user_role
            )  # 6
        else:
            self.page_archive = None

        # Wire auto-refresh to dashboard
        self.db.dashboard_refresh = self.page_dashboard.refresh_dashboard
        self.page_books.dashboard_refresh = self.page_dashboard.refresh_dashboard
        self.page_codes.dashboard_refresh = self.page_dashboard.refresh_dashboard
        self.page_scan.dashboard_refresh = self.page_dashboard.refresh_dashboard

        self.page_template.setContentsMargins(0, 0, 0, 0)
        self.page_template.setAutoFillBackground(True)

        # Add pages to stack (index order must match sidebar order)
        self.stack.addWidget(self.page_dashboard)  # 0
        self.stack.addWidget(self.page_books)  # 1
        self.stack.addWidget(self.page_codes)  # 2
        self.stack.addWidget(self.page_scan)  # 3
        self.stack.addWidget(self.page_print)  # 4
        self.stack.addWidget(self.page_settings)  # 5
        if self._has_archive:
            self.stack.addWidget(self.page_archive)  # 6
        self.stack.addWidget(self.page_template)  # index = 7

        h.addWidget(self.stack, 1)
        card_l.addWidget(body)

        # -------- Gradient Blue Background (behind card) --------
        background = QLabel()
        background.setObjectName("MainBackground")
        background.setStyleSheet(
            """
            QLabel#MainBackground {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0b1736, stop:1 #1f4788);
            }
        """
        )

        wrapper = QWidget()
        outer = QVBoxLayout(wrapper)
        outer.setContentsMargins(40, 40, 40, 40)
        outer.addWidget(card)

        container = QWidget()
        bg_stack = QStackedLayout(container)
        bg_stack.setStackingMode(QStackedLayout.StackAll)
        bg_stack.addWidget(background)
        bg_stack.addWidget(wrapper)
        wrapper.raise_()
        background.lower()

        self.setCentralWidget(container)

        self.sidebar_expanded = True
        self.switch_page(0)

        # Hide Archive button if not admin
        if not self._has_archive:
            self.btn_archive.hide()

        # Fade-in
        QTimer.singleShot(50, self.play_fade_in)

    # -------- Get user role from DB (helper) --------
    def get_user_role_from_db(self, username: str):
        try:
            with self.db.connect() as conn:
                c = conn.cursor()
                c.execute("SELECT role FROM users WHERE username=?", (username,))
                row = c.fetchone()
                return (row[0] if row else "user") or "user"
        except Exception:
            return "user"

    def play_fade_in(self):
        """انیمیشن ظاهر شدن نرم داشبورد در شروع"""
        self.setWindowOpacity(0)
        self.anim_in = QPropertyAnimation(self, b"windowOpacity")
        self.anim_in.setDuration(600)
        self.anim_in.setStartValue(0)
        self.anim_in.setEndValue(1)
        self.anim_in.start()

    # --- Lock to FullScreen & block resizing ---
    def _lock_fullscreen(self):
        self.showFullScreen()
        self.setMinimumSize(self.width(), self.height())
        self.setMaximumSize(self.width(), self.height())

    def changeEvent(self, e):
        super().changeEvent(e)
        if self.windowState() != Qt.WindowFullScreen:
            QTimer.singleShot(0, self._lock_fullscreen)

    # --- Sidebar ---
    def build_sidebar(self):
        sb = QFrame()
        sb.setStyleSheet(
            """
        background: #f4f5f7;
        border-right: 1px solid #d1d5db;
        """
        )
        sb.setMinimumWidth(250)
        sb.setMaximumWidth(250)

        v = QVBoxLayout(sb)
        v.setContentsMargins(10, 10, 10, 10)
        v.setSpacing(10)

        self.btn_home = self.nav_btn("الرئيسية", "icons/home.png")  # 0
        self.btn_books = self.nav_btn("إدارة الكتب", "icons/books.png")  # 1
        self.btn_codes = self.nav_btn("الباركود والرموز", "icons/barcode.png")  # 2
        self.btn_scan = self.nav_btn("مسح الباركود", "icons/scan.png")  # 3
        self.btn_print = self.nav_btn("طباعة الباركود", "icons/print.png")  # 4
        self.btn_set = self.nav_btn("الإعدادات", "icons/settings.png")  # 5
        self.btn_archive = self.nav_btn(
            "الأرشيف", "icons/archive.png"
        )  # 6 (admin only)
        self.btn_template = self.nav_btn(
            "تصميم قالب الطباعة", "icons/design.png"
        )  # 7 ← جدید

        # اتصال دکمه‌ها به صفحات
        self.btn_home.clicked.connect(lambda: self.switch_page(0))
        self.btn_books.clicked.connect(lambda: self.switch_page(1))
        self.btn_codes.clicked.connect(lambda: self.switch_page(2))
        self.btn_scan.clicked.connect(lambda: self.switch_page(3))
        self.btn_print.clicked.connect(lambda: self.switch_page(4))
        self.btn_set.clicked.connect(lambda: self.switch_page(5))
        self.btn_template.clicked.connect(lambda: self.switch_page(7))

        # اضافه کردن دکمه‌ها به سایدبار
        v.addWidget(self.btn_home)
        v.addWidget(self.btn_books)
        v.addWidget(self.btn_codes)
        v.addWidget(self.btn_scan)
        v.addWidget(self.btn_print)
        v.addWidget(self.btn_set)
        v.addWidget(self.btn_template)

        if self.user_role == "admin":
            self.btn_archive.clicked.connect(lambda: self.switch_page(6))
            v.addWidget(self.btn_archive)

        v.addStretch(1)
        return sb

    def nav_btn(self, text, icon):
        b = QPushButton(text)
        b.setCheckable(True)
        b.setIcon(QIcon(icon))
        b.setIconSize(QSize(45, 45))
        b.setMinimumHeight(45)
        b.setStyleSheet(
            """
            QPushButton { text-align:left; border:none; border-radius:8px; padding:10px 14px; }
            QPushButton:hover { background:#edf5ff; }
            QPushButton:checked { background:#d0e2ff; color:#0f62fe; font-weight:bold; }
        """
        )
        return b

    def switch_page(self, i):
        if i == 6 and not self._has_archive:
            QMessageBox.warning(
                self, "السماحيات", "هذه الصفحة متاحة للمسؤول (admin) فقط."
            )
            return

        self.stack.setCurrentIndex(i)

        buttons = [
            self.btn_home,
            self.btn_books,
            self.btn_codes,
            self.btn_scan,
            self.btn_print,
            self.btn_set,
            self.btn_template,
        ]
        if self._has_archive:
            buttons.append(self.btn_archive)

        for x, b in enumerate(buttons):
            b.setChecked(x == i)

    def toggle_sidebar(self):
        start = self.sidebar.width()
        end = 85 if self.sidebar_expanded else 250
        self.sidebar_expanded = not self.sidebar_expanded

        a1 = QPropertyAnimation(self.sidebar, b"minimumWidth")
        a2 = QPropertyAnimation(self.sidebar, b"maximumWidth")

        for a in (a1, a2):
            a.setDuration(280)
            a.setStartValue(start)
            a.setEndValue(end)
            a.setEasingCurve(QEasingCurve.InOutCubic)

        group = QParallelAnimationGroup(self)
        group.addAnimation(a1)
        group.addAnimation(a2)

        # ✅ هماهنگ‌سازی چارت با انیمیشن
        if hasattr(self.page_dashboard, "chart_view"):
            ch = self.page_dashboard.chart_view
            anim_ch = QPropertyAnimation(ch, b"maximumWidth")
            anim_ch.setDuration(280)
            anim_ch.setStartValue(ch.width())
            anim_ch.setEndValue(ch.width())
            anim_ch.setEasingCurve(QEasingCurve.InOutCubic)
            group.addAnimation(anim_ch)

        group.start()

        # def fin():
        #     buttons = [self.btn_home, self.btn_books, self.btn_codes,
        #             self.btn_scan, self.btn_print, self.btn_set]
        #     if self._has_archive:
        #         buttons.append(self.btn_archive)
        #     if end == 85:
        #         for b in buttons:
        #             b.setText("")
        #     else:
        #         self.btn_home.setText("الرئيسية")
        #         self.btn_books.setText("إدارة الكتب")
        #         self.btn_codes.setText("الباركود والرموز")
        #         self.btn_scan.setText("مسح الباركود")
        #         self.btn_print.setText("طباعة الباركود")
        #         self.btn_set.setText("الإعدادات")
        #         if self._has_archive:
        #             self.btn_archive.setText("الأرشيف")

        # g.finished.connect(fin)
        # g.start()

    # --- Auth ---
    def logout_user(self):
        reply = QMessageBox.question(
            self,
            "تأكيد الخروج",
            "هل ترغب بالخروج من النظام؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.db.logout_user()
            # برگشت به لاگین
            self.show_login()

    def show_login(self):
        dlg = GlassLogin(self.db, on_success_callback=None, parent=self)
        if dlg.exec_():
            # ورود مجدد
            self.user_role = (dlg.role or "user").lower()
            self.titlebar.lbl_user.setText(f"👤 المستخدم: {self.db.current_user}")
            want_archive = self.user_role == "admin"
            if want_archive and not self._has_archive:
                self.page_archive = ArchivePage(
                    self.db, self.db.current_user, user_role=self.user_role
                )
                self.stack.addWidget(self.page_archive)
                self.btn_archive.show()
                self._has_archive = True
            elif (not want_archive) and self._has_archive:
                self.btn_archive.hide()
                self._has_archive = False

            if hasattr(self.page_dashboard, "refresh_dashboard"):
                self.page_dashboard.refresh_dashboard()
        else:
            QApplication.instance().quit()


# ------------------ Bootstrap ------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    setup_app(app)

    db = Database()

    # نگه‌داشتن رفرنس‌ها تا GC پاک نکند
    windows = {"main": None}

    def open_main(role: str):
        # وقتی لاگین موفق شد، پنجره اصلی را باز کن
        w = MainWindow(db, user_role=(role or "user"))
        windows["main"] = w
        w.show()  # showFullScreen در _lock_fullscreen اعمال می‌شود

    # لاگین شیشه‌ای
    login = GlassLogin(db, on_success_callback=open_main)
    login.exec_()

    sys.exit(app.exec_())
