import sys

from PyQt6 import QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox, QInputDialog

from db_connection import PROJECT_ROOT, get_connection, load_ui


class AdminDashboardWindow(QtWidgets.QMainWindow):
    def __init__(self, admin_id, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.parent_window = parent
        load_ui(uic, "ADMIN-UI.ui", self)
        self.pushButton_4.clicked.connect(self.view_data)
        self.pushButton_5.clicked.connect(self.open_affiliation_requests)
        self.pushButton_6.clicked.connect(self.open_technical_submissions)
        self.pushButton_7.clicked.connect(self.view_tracking_sessions)
        self.pushButton_8.clicked.connect(self.view_users)
        self.pushButton.clicked.connect(self.logout)

    def _open_window(self, window):
        self.child_window = window
        self.child_window.show()
        self.hide()

    def open_affiliation_requests(self):
        from admin_operator_requests import AdminOperatorRequestsWindow
        self._open_window(AdminOperatorRequestsWindow(self.admin_id, self))

    def open_technical_submissions(self):
        from technical_submissions import TechnicalSubmissionReviewWindow
        self._open_window(TechnicalSubmissionReviewWindow(self.admin_id, self))

    def _view_table(self, table_name):
        from user_view import DatabaseViewWindow
        self.data_window = DatabaseViewWindow(table_name, parent=self)
        self.data_window.exec()

    def view_data(self):
        options = [
            ("Satellite", "Satellites"),
            ("SatelliteTransmitter", "Transmitters"),
            ("GroundStation", "Ground Stations"),
            ("TrackingSession", "Tracking Sessions"),
        ]
        selected, accepted = QInputDialog.getItem(
            self, "View Data", "Choose a table:", [label for _, label in options], 0, False
        )
        if accepted:
            table_name = next(name for name, label in options if label == selected)
            self._view_table(table_name)

    def view_tracking_sessions(self):
        self._view_table("TrackingSession")

    def view_users(self):
        self._view_table("Users")

    def logout(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AdminDashboardWindow(admin_id=1)
    window.show()
    sys.exit(app.exec())
