import sys

from PyQt6 import QtCore, QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox

from db_connection import PROJECT_ROOT, load_ui
from user_signup import UserSignUpWindow
from user_login import UserLoginWindow
from admin_signup import AdminSignUpWindow
from admin_login import AdminLoginWindow


class MenuWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        try:
            load_ui(uic, "Menu-UI.ui", self)
            self.pushButton.clicked.connect(self.handle_login)
            self.pushButton_2.clicked.connect(self.handle_signup)
            self.btn_close.clicked.connect(self.close)
            self.checkBox.clicked.connect(self.user_checked)
            self.checkBox_2.clicked.connect(self.admin_checked)
        except FileNotFoundError:
            self._build_screen()

    def _build_screen(self):
        self.setWindowTitle("Satellite Tracking System")
        self.resize(620, 450)
        central = QtWidgets.QWidget(self)
        central.setObjectName("centralwidget")
        central.setStyleSheet(
            f"QWidget#centralwidget {{ border-image: url('{PROJECT_ROOT / 'Images' / 'Background.jpg'}') 0 0 0 0 stretch stretch; }}"
        )
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)
        title = QtWidgets.QLabel("SATELLITE TRACKING SYSTEM")
        title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: white; font: bold 26px 'Times New Roman';")
        layout.addWidget(title)
        self.checkBox = QtWidgets.QRadioButton("User")
        self.checkBox_2 = QtWidgets.QRadioButton("Administrator")
        self.checkBox.setStyleSheet("color: white; font: 16px 'Times New Roman';")
        self.checkBox_2.setStyleSheet("color: white; font: 16px 'Times New Roman';")
        layout.addWidget(self.checkBox)
        layout.addWidget(self.checkBox_2)
        self.pushButton = QtWidgets.QPushButton("LOG IN")
        self.pushButton_2 = QtWidgets.QPushButton("SIGN UP")
        self.btn_close = QtWidgets.QPushButton("CLOSE")
        self.btn_close.setStyleSheet(
            "color: white; background: rgb(20, 90, 176); font: bold 14px 'Times New Roman';"
        )
        layout.addWidget(self.pushButton)
        layout.addWidget(self.pushButton_2)
        layout.addWidget(self.btn_close)
        self.pushButton.clicked.connect(self.handle_login)
        self.pushButton_2.clicked.connect(self.handle_signup)
        self.btn_close.clicked.connect(self.close)

    def user_checked(self):
        if self.checkBox.isChecked():
            self.checkBox_2.setChecked(False)

    def admin_checked(self):
        if self.checkBox_2.isChecked():
            self.checkBox.setChecked(False)

    def _open_selected(self, signup):
        if self.checkBox.isChecked():
            window_type = UserSignUpWindow if signup else UserLoginWindow
        elif self.checkBox_2.isChecked():
            window_type = AdminSignUpWindow if signup else AdminLoginWindow
        else:
            QMessageBox.warning(self, "Selection Required", "Select User or Administrator.")
            return
        self.child_window = window_type(parent=self)
        self.child_window.show()
        self.hide()

    def handle_login(self):
        self._open_selected(False)

    def handle_signup(self):
        self._open_selected(True)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MenuWindow()
    window.show()
    sys.exit(app.exec())
