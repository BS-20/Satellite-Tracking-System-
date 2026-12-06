import sys

from PyQt6 import QtWidgets, uic
import resources_rc  # Register the UI image resources when this module is launched directly.

from db_connection import load_ui


class AdminDashboardWindow(QtWidgets.QMainWindow):
    def __init__(self, admin_id, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.parent_window = parent
        self.child_window = None

        load_ui(uic, "ADMIN-UI.ui", self)
        # Keep these object names aligned with ADMIN-UI.ui in Qt Designer.
        self.pushButton_4.clicked.connect(self.open_view_data)
        self.pushButton_5.clicked.connect(self.open_view_requests)
        self.pushButton.clicked.connect(self.logout)

    def _open_window(self, window):
        self.child_window = window
        self.child_window.show()
        self.hide()

    def open_view_data(self):
        self._open_window(AdminViewDataWindow(self.admin_id, self))

    def open_view_requests(self):
        self._open_window(AdminViewRequestsWindow(self.admin_id, self))

    def logout(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()


class AdminViewDataWindow(QtWidgets.QMainWindow):
    def __init__(self, admin_id, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.parent_window = parent
        self.table_window = None

        load_ui(uic, "Admin-ViewData.ui", self)
        self.btn_view_satellites.clicked.connect(lambda: self.view_table("Satellite"))
        self.btn_view_transmitters.clicked.connect(lambda: self.view_table("SatelliteTransmitter"))
        self.btn_view_ground_stations.clicked.connect(lambda: self.view_table("GroundStation"))
        self.btn_view_antennas.clicked.connect(lambda: self.view_table("Antennas"))
        self.btn_view_users.clicked.connect(lambda: self.view_table("Users"))
        self.btn_view_observations.clicked.connect(lambda: self.view_table("ObservationRequests"))
        self.btn_view_tracking_sessions.clicked.connect(lambda: self.view_table("TrackingSession"))
        self.btn_back.clicked.connect(self.go_back)

    def view_table(self, table_name):
        from user_view import DatabaseViewWindow

        self.table_window = DatabaseViewWindow(table_name, parent=self)
        self.table_window.exec()

    def go_back(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()

    def closeEvent(self, event):
        if self.parent_window:
            self.parent_window.show()
        super().closeEvent(event)


class AdminViewRequestsWindow(QtWidgets.QMainWindow):
    def __init__(self, admin_id, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.parent_window = parent
        self.child_window = None

        load_ui(uic, "Admin-ViewRequests.ui", self)
        self.btn_operator_applications.clicked.connect(self.open_operator_applications)
        self.btn_technical_submissions.clicked.connect(self.open_technical_submissions)
        self.btn_back.clicked.connect(self.go_back)

    def _open_review(self, window):
        self.child_window = window
        self.child_window.show()
        self.hide()

    def open_operator_applications(self):
        from admin_operator_requests import AdminOperatorRequestsWindow

        self._open_review(AdminOperatorRequestsWindow(self.admin_id, self))

    def open_technical_submissions(self):
        from technical_submissions import TechnicalSubmissionReviewWindow

        self._open_review(TechnicalSubmissionReviewWindow(self.admin_id, self))

    def go_back(self):
        self.close()
        if self.parent_window:
            self.parent_window.show()

    def closeEvent(self, event):
        if self.parent_window:
            self.parent_window.show()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AdminDashboardWindow(admin_id=1)
    window.show()
    sys.exit(app.exec())
