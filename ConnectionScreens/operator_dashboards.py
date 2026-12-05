import sys
from datetime import date

import pyodbc
from PyQt6 import QtCore, QtWidgets, uic
from PyQt6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFormLayout, QLineEdit, QMessageBox, QPushButton,
    QTextEdit, QVBoxLayout, QHBoxLayout,
)

from db_connection import PROJECT_ROOT, get_connection, load_ui, user_has_role


class SatelliteSubmissionDialog(QDialog):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.setWindowTitle("Submit Satellite")
        self.resize(560, 600)
        self._build_form()

    def _build_form(self):
        self.setStyleSheet(
            f"QDialog {{ border-image: url('{PROJECT_ROOT / 'Images' / 'Background.jpg'}') 0 0 0 0 stretch stretch; }}"
            "QLabel { color: white; font: 12px 'Times New Roman'; }"
            "QLineEdit, QTextEdit, QDateEdit { background: white; color: black; padding: 5px; }"
        )
        layout = QVBoxLayout(self)
        title = QtWidgets.QLabel("SUBMIT SATELLITE")
        title.setStyleSheet("font: bold 22px 'Times New Roman';")
        title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        form = QFormLayout()
        self.satellite_id = QLineEdit()
        self.name = QLineEdit()
        self.norad = QLineEdit()
        self.status = QLineEdit()
        self.alt_name = QLineEdit()
        self.country = QLineEdit()
        self.launch_date = QDateEdit()
        self.launch_date.setCalendarPopup(True)
        self.launch_date.setDate(QtCore.QDate.currentDate())
        self.description = QTextEdit()
        for label, widget in (
            ("Satellite ID:", self.satellite_id),
            ("Satellite Name:", self.name),
            ("NORAD Number:", self.norad),
            ("Status:", self.status),
            ("Alternate Name:", self.alt_name),
            ("Country of Origin:", self.country),
            ("Launched Date:", self.launch_date),
            ("Description:", self.description),
        ):
            form.addRow(label, widget)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        submit = QPushButton("SUBMIT FOR REVIEW")
        cancel = QPushButton("CANCEL")
        submit.clicked.connect(self.submit)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(submit)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

    def submit(self):
        satellite_id = self.satellite_id.text().strip()
        name = self.name.text().strip()
        norad_text = self.norad.text().strip()
        if not satellite_id or not name:
            QMessageBox.warning(self, "Missing Information", "Satellite ID and name are required.")
            return
        if norad_text and not norad_text.isdigit():
            QMessageBox.warning(self, "Invalid NORAD Number", "Enter a whole number or leave it blank.")
            return
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            if not user_has_role(cursor, self.user_id, "SatelliteOperator"):
                QMessageBox.warning(self, "Access Denied", "An approved Satellite Operator role is required.")
                return
            cursor.execute(
                """
                INSERT INTO dbo.TechnicalSubmission
                    (SubmissionType, SubmissionDate, SStatus, SubmittedByUserID)
                OUTPUT INSERTED.SubmissionID
                VALUES ('Satellite', ?, 'Pending', ?)
                """,
                (date.today(), self.user_id),
            )
            submission_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO dbo.Satellite
                    (SatelliteID, SatelliteName, NORAD, SatelliteStatus, AltName,
                     CountryofOrigin, LaunchedDate, SDescription, SubmissionID)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    satellite_id, name, int(norad_text) if norad_text else None,
                    self.status.text().strip() or None,
                    self.alt_name.text().strip() or None,
                    self.country.text().strip() or None,
                    self.launch_date.date().toPyDate(),
                    self.description.toPlainText().strip() or None,
                    submission_id,
                ),
            )
            conn.commit()
            QMessageBox.information(self, "Submitted", "Satellite submitted for administrator review.")
            self.accept()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not submit satellite:\n{error}")
        finally:
            if conn:
                conn.close()


class GroundStationSubmissionDialog(QDialog):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.setWindowTitle("Submit Ground Station")
        self.resize(560, 500)
        self._build_form()

    def _build_form(self):
        self.setStyleSheet(
            f"QDialog {{ border-image: url('{PROJECT_ROOT / 'Images' / 'Background.jpg'}') 0 0 0 0 stretch stretch; }}"
            "QLabel { color: white; font: 12px 'Times New Roman'; }"
            "QLineEdit { background: white; color: black; padding: 5px; }"
        )
        layout = QVBoxLayout(self)
        title = QtWidgets.QLabel("SUBMIT GROUND STATION")
        title.setStyleSheet("font: bold 22px 'Times New Roman';")
        title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        form = QFormLayout()
        self.station_id = QLineEdit()
        self.name = QLineEdit()
        self.location = QLineEdit()
        self.qth = QLineEdit()
        self.latitude = QLineEdit()
        self.longitude = QLineEdit()
        self.altitude = QLineEdit()
        for label, widget in (
            ("Station ID:", self.station_id),
            ("Station Name:", self.name),
            ("Location:", self.location),
            ("QTH Locator:", self.qth),
            ("Latitude:", self.latitude),
            ("Longitude:", self.longitude),
            ("Altitude:", self.altitude),
        ):
            form.addRow(label, widget)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        submit = QPushButton("SUBMIT FOR REVIEW")
        cancel = QPushButton("CANCEL")
        submit.clicked.connect(self.submit)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(submit)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

    def submit(self):
        station_id = self.station_id.text().strip()
        name = self.name.text().strip()
        if not station_id or not name:
            QMessageBox.warning(self, "Missing Information", "Station ID and name are required.")
            return
        try:
            latitude = float(self.latitude.text()) if self.latitude.text().strip() else None
            longitude = float(self.longitude.text()) if self.longitude.text().strip() else None
            altitude = float(self.altitude.text()) if self.altitude.text().strip() else None
            if latitude is not None and not -90 <= latitude <= 90:
                raise ValueError("Latitude must be between -90 and 90.")
            if longitude is not None and not -180 <= longitude <= 180:
                raise ValueError("Longitude must be between -180 and 180.")
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Location", str(error))
            return
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            if not user_has_role(cursor, self.user_id, "GroundStationOperator"):
                QMessageBox.warning(self, "Access Denied", "An approved Ground Station Operator role is required.")
                return
            cursor.execute(
                """
                INSERT INTO dbo.TechnicalSubmission
                    (SubmissionType, SubmissionDate, SStatus, SubmittedByUserID)
                OUTPUT INSERTED.SubmissionID
                VALUES ('GroundStation', ?, 'Pending', ?)
                """,
                (date.today(), self.user_id),
            )
            submission_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO dbo.GroundStation
                    (GStationID, GStationName, GLocation, QTHLocator, SubmissionID,
                     Latitude, Longitude, Altitude)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    station_id, name, self.location.text().strip() or None,
                    self.qth.text().strip() or None, submission_id,
                    latitude, longitude, altitude,
                ),
            )
            conn.commit()
            QMessageBox.information(self, "Submitted", "Ground station submitted for administrator review.")
            self.accept()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not submit ground station:\n{error}")
        finally:
            if conn:
                conn.close()


class TransmitterSubmissionDialog(QDialog):
    """Attach a transmitter directly to an approved satellite, per the ERD."""

    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.setWindowTitle("Add Transmitter")
        self.resize(520, 460)
        self._build_form()
        self._load_satellites()

    def _build_form(self):
        self.setStyleSheet(
            f"QDialog {{ border-image: url('{PROJECT_ROOT / 'Images' / 'Background.jpg'}') 0 0 0 0 stretch stretch; }}"
            "QLabel { color: white; font: 12px 'Times New Roman'; }"
            "QLineEdit, QComboBox { background: white; color: black; padding: 5px; }"
        )
        layout = QVBoxLayout(self)
        title = QtWidgets.QLabel("ADD TRANSMITTER")
        title.setStyleSheet("font: bold 22px 'Times New Roman';")
        title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        form = QFormLayout()
        self.satellite_combo = QComboBox()
        self.transmitter_id = QLineEdit()
        self.frequency = QLineEdit()
        self.mode = QLineEdit()
        self.service = QLineEdit()
        self.status = QLineEdit()
        self.description = QLineEdit()
        for label, widget in (
            ("Satellite:", self.satellite_combo),
            ("Transmitter ID:", self.transmitter_id),
            ("Center Frequency (MHz):", self.frequency),
            ("Mode:", self.mode),
            ("Service:", self.service),
            ("Status:", self.status),
            ("Description:", self.description),
        ):
            form.addRow(label, widget)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.submit_button = QPushButton("ADD TRANSMITTER")
        cancel_button = QPushButton("CANCEL")
        self.submit_button.clicked.connect(self.submit)
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.submit_button)
        buttons.addWidget(cancel_button)
        layout.addLayout(buttons)

    def _load_satellites(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT S.SatelliteID, S.SatelliteName
                FROM dbo.Satellite S
                INNER JOIN dbo.TechnicalSubmission TS ON TS.SubmissionID = S.SubmissionID
                WHERE TS.SStatus IN ('Approved', 'Imported')
                ORDER BY S.SatelliteName
                """
            )
            for satellite_id, name in cursor.fetchall():
                self.satellite_combo.addItem(
                    f"{name or satellite_id} ({satellite_id})", satellite_id
                )
            self.submit_button.setEnabled(self.satellite_combo.count() > 0)
            if not self.satellite_combo.count():
                self.satellite_combo.addItem("No approved satellites available")
        except pyodbc.Error as error:
            self.submit_button.setEnabled(False)
            QMessageBox.critical(self, "Database Error", f"Could not load satellites:\n{error}")
        finally:
            if conn:
                conn.close()

    def submit(self):
        transmitter_id = self.transmitter_id.text().strip()
        satellite_id = self.satellite_combo.currentData()
        frequency_text = self.frequency.text().strip()
        if not satellite_id or not transmitter_id or not frequency_text:
            QMessageBox.warning(
                self, "Missing Information",
                "Select a satellite and enter a transmitter ID and center frequency.",
            )
            return
        try:
            center_frequency = float(frequency_text)
            if center_frequency <= 0:
                raise ValueError("Center frequency must be greater than zero.")
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Frequency", str(error))
            return

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            if not user_has_role(cursor, self.user_id, "SatelliteOperator"):
                QMessageBox.warning(
                    self, "Access Denied",
                    "An approved Satellite Operator role is required.",
                )
                return
            cursor.execute(
                """
                INSERT INTO dbo.SatelliteTransmitter
                    (TransmitterID, CenterFrequency, Mode, TService, TStatus,
                     TDescription, SatelliteID)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    transmitter_id, center_frequency,
                    self.mode.text().strip() or None,
                    self.service.text().strip() or None,
                    self.status.text().strip() or None,
                    self.description.text().strip() or None,
                    satellite_id,
                ),
            )
            conn.commit()
            QMessageBox.information(self, "Transmitter Added", "The transmitter was added to the satellite.")
            self.accept()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not add transmitter:\n{error}")
        finally:
            if conn:
                conn.close()


class _OperatorDashboard(QtWidgets.QMainWindow):
    role_name = None
    ui_name = None

    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.parent_window = parent
        load_ui(uic, self.ui_name, self)
        self.show_sessions = self._open_sessions
        self.view_satellites = lambda: self._view_table("Satellite")
        self.view_ground_stations = lambda: self._view_table("GroundStation")
        self.home = self.go_home

    def _check_role(self):
        conn = None
        try:
            conn = get_connection()
            if not user_has_role(conn.cursor(), self.user_id, self.role_name):
                QMessageBox.warning(self, "Access Denied", "This account does not have this approved role.")
                self.close()
                if self.parent_window:
                    self.parent_window.show()
                return False
            return True
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not verify role:\n{error}")
            self.close()
            return False
        finally:
            if conn:
                conn.close()

    def _view_table(self, table_name):
        from user_view import DatabaseViewWindow
        self.data_window = DatabaseViewWindow(table_name, parent=self)
        self.data_window.exec()

    def _open_sessions(self):
        from tracking_sessions import TrackingSessionsWindow
        self.sessions_window = TrackingSessionsWindow(
            self.user_id, self.role_name, self
        )
        self.sessions_window.show()

    def go_home(self):
        self.close()
        if self.parent_window:
            self.parent_window.check_user_status()
            self.parent_window.show()


class SatelliteOperatorDashboard(_OperatorDashboard):
    role_name = "SatelliteOperator"
    ui_name = "SatelliteOperator.ui"

    def __init__(self, user_id, parent=None):
        super().__init__(user_id, parent)
        self.pushButton.clicked.connect(self.submit_satellite)
        self.pushButton_3.clicked.connect(self.show_sessions)
        self.pushButton_4.clicked.connect(self.home)
        self.pushButton_5.clicked.connect(self.view_satellites)
        self.pushButton_6.clicked.connect(self.submit_observation_request)
        self._check_role()

    def submit_observation_request(self):
        from observation_requests import SatelliteObservationRequestWindow
        self.request_window = SatelliteObservationRequestWindow(self.user_id, self)
        self.request_window.exec()

    def submit_satellite(self):
        self.submission_window = SatelliteSubmissionDialog(self.user_id, self)
        self.submission_window.exec()


class GroundStationOperatorDashboard(_OperatorDashboard):
    role_name = "GroundStationOperator"
    ui_name = "GroundStationOperator.ui"

    def __init__(self, user_id, parent=None):
        super().__init__(user_id, parent)
        self.pushButton.clicked.connect(self.open_incoming_requests)
        self.pushButton_2.clicked.connect(self.show_sessions)
        self.pushButton_3.clicked.connect(self.home)
        self.pushButton_4.clicked.connect(self.view_ground_stations)
        self.pushButton_5.clicked.connect(self.submit_ground_station)
        self._check_role()

    def open_incoming_requests(self):
        from observation_requests import GroundStationRequestReviewWindow
        self.requests_window = GroundStationRequestReviewWindow(self.user_id, self)
        self.requests_window.show()

    def submit_ground_station(self):
        self.submission_window = GroundStationSubmissionDialog(self.user_id, self)
        self.submission_window.exec()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = SatelliteOperatorDashboard(user_id=1)
    window.show()
    sys.exit(app.exec())
