import sys

import bcrypt
import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox

import resources_rc
from db_connection import get_connection, load_ui


class UserLoginWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self._load_screen()
        self.lineEdit_username.setPlaceholderText("Username")
        self.lineEdit_password.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.pushButton_login.clicked.connect(self.handle_login)
        self.btn_back.clicked.connect(self.go_back)

    def _load_screen(self):
        load_ui(uic, "User-login-UI.ui", self)

    def handle_login(self):
        username = self.lineEdit_username.text().strip()
        password = self.lineEdit_password.text()
        if not username or not password:
            QMessageBox.warning(self, "Missing Information", "Enter your username and password.")
            return
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT UserID, PasswordHash, FirstName, LastName
                FROM dbo.Users
                WHERE UserName = ?
                """,
                (username,),
            )
            row = cursor.fetchone()
            if not row:
                QMessageBox.warning(self, "Login Failed", "Username was not found.")
                return
            if not row[1]:
                QMessageBox.warning(
                    self, "Password Reset Required",
                    "This existing account has no password hash yet. Register a new account or ask the administrator to set a password.",
                )
                return
            if not bcrypt.checkpw(password.encode("utf-8"), row[1].encode("utf-8")):
                QMessageBox.warning(self, "Login Failed", "Incorrect password.")
                return
            QMessageBox.information(
                self, "Success",
                f"Welcome back, {(row[2] or '')} {(row[3] or '')}".strip() + "!",
            )
            from user_view import ViewDataWindow
            self.dashboard = ViewDataWindow(user_id=row[0], parent=self.parent_window)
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
    window = UserLoginWindow()
    window.show()
    sys.exit(app.exec())
