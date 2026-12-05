import sys

import bcrypt
import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox

from db_connection import get_connection, load_ui


class AdminLoginWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        load_ui(uic, "Admin-Login-UI.ui", self)
        self.lineEdit_password.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.pushButton_login.clicked.connect(self.handle_login)
        self.btn_back.clicked.connect(self.go_back)

    def handle_login(self):
        email = self.lineEdit_email.text().strip()
        password = self.lineEdit_password.text()
        if not email or not password:
            QMessageBox.warning(self, "Missing Information", "Enter your email and password.")
            return
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT AdminID, PasswordHash, FirstName, LastName FROM dbo.Admins WHERE EmailAddress = ?",
                (email,),
            )
            row = cursor.fetchone()
            if not row:
                QMessageBox.warning(self, "Login Failed", "Email address was not found.")
                return
            if not row[1]:
                QMessageBox.warning(
                    self, "Password Reset Required",
                    "This existing administrator account has no password hash yet.",
                )
                return
            if not bcrypt.checkpw(password.encode("utf-8"), row[1].encode("utf-8")):
                QMessageBox.warning(self, "Login Failed", "Incorrect password.")
                return
            QMessageBox.information(
                self, "Success",
                f"Welcome, Admin {(row[2] or '')} {(row[3] or '')}".strip() + "!",
            )
            from admin_dashboard import AdminDashboardWindow
            self.dashboard = AdminDashboardWindow(row[0], self.parent_window)
            self.dashboard.show()
            self.close()
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not sign in:\n{error}")
        finally:
            if conn:
                conn.close()

    def go_back(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AdminLoginWindow()
    window.show()
    sys.exit(app.exec())
