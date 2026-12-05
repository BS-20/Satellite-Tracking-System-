import re
import sys

import bcrypt
import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox

from db_connection import get_connection, load_ui


class AdminSignUpWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        load_ui(uic, "Admin-SignUP-UI.ui", self)
        self.lineEdit_password.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.pushButton_signup.clicked.connect(self.handle_signup)
        self.btn_back.clicked.connect(self.go_back)

    def handle_signup(self):
        first_name = self.lineEdit_firstname.text().strip()
        last_name = self.lineEdit_lastname.text().strip()
        cnic = self.lineEdit_cnic.text().strip()
        email = self.lineEdit_email.text().strip()
        password = self.lineEdit_password.text()
        if not all((first_name, last_name, cnic, email, password)):
            QMessageBox.warning(self, "Missing Information", "Complete all fields.")
            return
        if not re.fullmatch(r"\d{5}-\d{7}-\d", cnic):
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
                INSERT INTO dbo.Admins
                    (AdminName, FirstName, LastName, CNICNumber, EmailAddress, PasswordHash)
                OUTPUT INSERTED.AdminID
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{first_name} {last_name}", first_name, last_name,
                    cnic, email, password_hash,
                ),
            )
            admin_id = cursor.fetchone()[0]
            conn.commit()
            QMessageBox.information(self, "Success", "Administrator successfully registered.")
            from admin_dashboard import AdminDashboardWindow
            self.dashboard = AdminDashboardWindow(admin_id, self.parent_window)
            self.dashboard.show()
            self.close()
        except pyodbc.IntegrityError:
            if conn:
                conn.rollback()
            QMessageBox.warning(self, "Registration Failed", "That email address or CNIC is already registered.")
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not register administrator:\n{error}")
        finally:
            if conn:
                conn.close()

    def go_back(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AdminSignUpWindow()
    window.show()
    sys.exit(app.exec())
