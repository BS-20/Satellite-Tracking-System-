import re
import sys

import bcrypt
import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox

import resources_rc
from db_connection import get_connection, load_ui


class UserSignUpWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        load_ui(uic, "User-SignUP-UI.ui", self)
        self.input_username = self.lineEdit
        self.input_password = self.lineEdit_2
        self.input_email = self.lineEdit_3
        self.input_first = self.lineEdit_4
        self.input_last = self.lineEdit_5
        self.input_cnic = self.lineEdit_6
        self.signup_button = self.pushButton
        self.input_password.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.signup_button.clicked.connect(self.handle_signup)
        self.btn_back.clicked.connect(self.go_back)

    def handle_signup(self):
        first_name = self.input_first.text().strip()
        last_name = self.input_last.text().strip()
        username = self.input_username.text().strip()
        email = self.input_email.text().strip()
        password = self.input_password.text()
        cnic = self.input_cnic.text().strip() if self.input_cnic else ""
        if not all((first_name, last_name, username, email, password)):
            QMessageBox.warning(self, "Missing Information", "Complete all required fields.")
            return
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            QMessageBox.warning(self, "Invalid Email", "Enter a valid email address.")
            return
        if cnic and not re.fullmatch(r"\d{5}-\d{7}-\d", cnic):
            QMessageBox.warning(self, "Invalid CNIC", "Use the format 12345-1234567-1.")
            return
        if len(password) < 8 or not re.search(r"\d", password) or not re.search(r"[A-Z]", password):
            QMessageBox.warning(
                self, "Invalid Password",
                "Password must be at least 8 characters and include a number and uppercase letter.",
            )
            return
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO dbo.Users
                    (UserName, FirstName, LastName, CNICNumber, EmailAddress, PasswordHash)
                OUTPUT INSERTED.UserID
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (username, first_name, last_name, cnic or None, email, password_hash),
            )
            user_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO dbo.UserRole (UserID, RoleID)
                SELECT ?, R.RoleID FROM dbo.[Role] R WHERE R.RoleName = 'User'
                AND NOT EXISTS
                    (SELECT 1 FROM dbo.UserRole WHERE UserID = ? AND RoleID = R.RoleID)
                """,
                (user_id, user_id),
            )
            conn.commit()
            QMessageBox.information(self, "Success", "User successfully registered.")
            from user_view import ViewDataWindow
            self.dashboard = ViewDataWindow(user_id=user_id, parent=self.parent_window)
            self.dashboard.show()
            self.close()
        except pyodbc.IntegrityError:
            if conn:
                conn.rollback()
            QMessageBox.warning(
                self, "Registration Failed",
                "That username, email address, or CNIC is already registered.",
            )
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not register user:\n{error}")
        finally:
            if conn:
                conn.close()

    def go_back(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = UserSignUpWindow()
    window.show()
    sys.exit(app.exec())
