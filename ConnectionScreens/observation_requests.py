import sys

import pyodbc
from PyQt6 import QtCore, QtWidgets, uic
from PyQt6.QtWidgets import QMessageBox, QTableWidgetItem

from db_connection import get_connection, load_ui, user_has_role
from column_search import ColumnSearchControls, filter_table_rows


def _make_combo_searchable(combo):
    combo.setEditable(True)
    combo.setInsertPolicy(QtWidgets.QComboBox.InsertPolicy.NoInsert)
    completer = QtWidgets.QCompleter(combo.model(), combo)
    completer.setCompletionMode(QtWidgets.QCompleter.CompletionMode.PopupCompletion)
    completer.setFilterMode(QtCore.Qt.MatchFlag.MatchContains)
    completer.setCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive)
    combo.setCompleter(completer)
    combo.setMaxVisibleItems(20)


def _selected_combo_data(combo):
    index = combo.currentIndex()
    if index < 0 or combo.currentText() != combo.itemText(index):
        return None
    return combo.itemData(index)


class SatelliteObservationRequestWindow(QtWidgets.QDialog):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        load_ui(uic, "SatelliteOperatorObservationRequest.ui", self)
        for combo in (self.comboBox, self.comboBox_2, self.comboBox_3):
            _make_combo_searchable(combo)
        self.dateEdit.setDate(QtCore.QDate.currentDate())
        self.dateEdit.setMinimumDate(QtCore.QDate.currentDate())
        self.comboBox.currentIndexChanged.connect(self.load_transmitters)
        self.pushButton.clicked.connect(self.submit_request)
        self.btnCancel.clicked.connect(self.reject)
        self.load_satellites()
        self.load_ground_stations()

    def load_satellites(self):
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
                self.comboBox.addItem(f"{name or satellite_id} ({satellite_id})", satellite_id)
            self.load_transmitters()
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load satellites:\n{error}")
        finally:
            if conn:
                conn.close()

    def load_ground_stations(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT GS.GStationID, GS.GStationName,
                       CASE WHEN EXISTS
                       (
                           SELECT 1
                           FROM dbo.UserRole UR
                           INNER JOIN dbo.[Role] R ON R.RoleID = UR.RoleID
                           WHERE UR.UserID = TS.SubmittedByUserID
                             AND R.RoleName = 'GroundStationOperator'
                       ) THEN TS.SubmittedByUserID ELSE NULL END AS GroundOperatorUserID
                FROM dbo.GroundStation GS
                INNER JOIN dbo.TechnicalSubmission TS ON TS.SubmissionID = GS.SubmissionID
                WHERE TS.SStatus IN ('Approved', 'Imported')
                ORDER BY GS.GStationName
                """
            )
            for station_id, name, operator_user_id in cursor.fetchall():
                display_name = f"{name or station_id} ({station_id})"
                self.comboBox_2.addItem(
                    display_name, (station_id, operator_user_id)
                )
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load ground stations:\n{error}")
        finally:
            if conn:
                conn.close()

    def load_transmitters(self):
        satellite_id = _selected_combo_data(self.comboBox)
        self.comboBox_3.clear()
        if not satellite_id:
            self.comboBox_3.addItem("Select a satellite first", None)
            self.comboBox_3.setEnabled(False)
            return
        self.comboBox_3.setEnabled(True)
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT TransmitterID, CenterFrequency, Mode
                FROM dbo.SatelliteTransmitter
                WHERE SatelliteID = ?
                ORDER BY CenterFrequency
                """,
                (satellite_id,),
            )
            transmitters = cursor.fetchall()
            if not transmitters:
                self.comboBox_3.addItem(
                    "No transmitters linked to this satellite — add one first", None
                )
                self.comboBox_3.setEnabled(False)
                return
            for transmitter_id, frequency, mode in transmitters:
                self.comboBox_3.addItem(
                    f"{frequency or 'Unknown'} Hz / {mode or 'Unknown'} ({transmitter_id})",
                    transmitter_id,
                )
            self.comboBox_3.setCurrentIndex(0)
        except pyodbc.Error as error:
            self.comboBox_3.clear()
            self.comboBox_3.addItem("Transmitter list could not be loaded", None)
            self.comboBox_3.setEnabled(False)
            QMessageBox.critical(self, "Database Error", f"Could not load transmitters:\n{error}")
        finally:
            if conn:
                conn.close()

    def submit_request(self):
        satellite_id = _selected_combo_data(self.comboBox)
        station = _selected_combo_data(self.comboBox_2)
        transmitter_id = _selected_combo_data(self.comboBox_3)
        if not satellite_id or not station or not transmitter_id:
            QMessageBox.warning(
                self, "Missing Information",
                "A satellite, ground station, and transmitter are required.",
            )
            return
        station_id, ground_operator_user_id = station
        requested_date = self.dateEdit.date().toPyDate()
        start_time = self.timeEdit.time().toString("HH:mm:ss")
        end_time = self.timeEdit_2.time().toString("HH:mm:ss")
        if start_time >= end_time:
            QMessageBox.warning(self, "Invalid Time", "The preferred end time must be after the start time.")
            return
        requested_start = QtCore.QDateTime(self.dateEdit.date(), self.timeEdit.time())
        if requested_start <= QtCore.QDateTime.currentDateTime():
            QMessageBox.warning(
                self, "Invalid Observation Date",
                "Choose a start date and time in the future.",
            )
            return

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            if not user_has_role(cursor, self.user_id, "SatelliteOperator"):
                QMessageBox.warning(self, "Access Denied", "An approved Satellite Operator role is required.")
                return
            if not user_has_role(cursor, ground_operator_user_id, "GroundStationOperator"):
                QMessageBox.warning(
                    self, "Unavailable Ground Station",
                    "The selected station does not have an active ground station operator.",
                )
                return
            cursor.execute(
                """
                SELECT TOP (1) 1
                WHERE EXISTS
                (
                    SELECT 1
                    FROM dbo.ObservationRequests O
                    WHERE O.GStationID = ? AND O.RequestDate = ?
                      AND O.RequestStatus IN ('Pending', 'Approved')
                      AND O.RequestStartTime < ? AND O.RequestEndTime > ?
                )
                OR EXISTS
                (
                    SELECT 1
                    FROM dbo.TrackingSession TS
                    WHERE TS.GStationID = ? AND TS.TSDate = ?
                      AND TS.StartTime < ? AND TS.EndTime > ?
                )
                """,
                (
                    station_id, requested_date, end_time, start_time,
                    station_id, requested_date, end_time, start_time,
                ),
            )
            if cursor.fetchone():
                QMessageBox.warning(
                    self, "Station Unavailable",
                    "This ground station already has a pending, approved, or scheduled observation "
                    "that overlaps the selected time. Choose another time.",
                )
                return
            cursor.execute(
                """
                INSERT INTO dbo.ObservationRequests
                    (RequestStartTime, RequestEndTime, RequestDate,
                     RequesterUserID, GroundOperatorUserID, RequestStatus,
                     SatelliteID, GStationID, TransmitterID, RequestNotes)
                VALUES (?, ?, ?, ?, ?, 'Pending', ?, ?, ?, ?)
                """,
                (
                    start_time, end_time, requested_date, self.user_id,
                    ground_operator_user_id, satellite_id, station_id,
                    transmitter_id, self.textEdit.toPlainText().strip() or None,
                ),
            )
            conn.commit()
            QMessageBox.information(self, "Request Submitted", "The observation request was sent to the ground station operator.")
            self.accept()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not submit request:\n{error}")
        finally:
            if conn:
                conn.close()


class GroundStationRequestReviewWindow(QtWidgets.QMainWindow):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.request_ids = []
        load_ui(uic, "TrackingSessionApprovalGS.ui", self)
        self.tableWidget.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tableWidget.setSelectionMode(
            QtWidgets.QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tableWidget.cellClicked.connect(self.display_selected_request)
        self.lineEdit_search.setPlaceholderText("Search selected fields...")
        self.search_controls = ColumnSearchControls(self.lineEdit_search, self.tableWidget)
        self.search_controls.changed.connect(
            lambda: self.filter_requests(self.lineEdit_search.text())
        )
        self.radioButton.clicked.connect(lambda: self.decide_request("Approved"))
        self.radioButton_2.clicked.connect(lambda: self.decide_request("Rejected"))
        self.btn_refresh.clicked.connect(self.load_pending_requests)
        self.btn_back.clicked.connect(self.go_back)
        self.load_pending_requests()

    def load_pending_requests(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT O.ORequestID, S.SatelliteName, G.GStationName,
                       O.RequestStartTime, O.RequestEndTime, O.RequestDate,
                       U.UserName, O.RequestNotes
                FROM dbo.ObservationRequests O
                INNER JOIN dbo.Satellite S ON S.SatelliteID = O.SatelliteID
                INNER JOIN dbo.GroundStation G ON G.GStationID = O.GStationID
                INNER JOIN dbo.Users U ON U.UserID = O.RequesterUserID
                WHERE O.GroundOperatorUserID = ? AND O.RequestStatus = 'Pending'
                ORDER BY O.RequestDate, O.RequestStartTime, O.ORequestID
                """,
                (self.user_id,),
            )
            rows = cursor.fetchall()
            self.request_ids = [row[0] for row in rows]
            self.tableWidget.clear()
            self.tableWidget.setColumnCount(6)
            self.tableWidget.setHorizontalHeaderLabels(
                ["Request ID", "Satellite", "Ground Station", "Requested Time", "Date", "Requested By"]
            )
            self.search_controls.set_columns(
                ["Request ID", "Satellite", "Ground Station", "Requested Time", "Date", "Requested By"]
            )
            self.tableWidget.setRowCount(len(rows))
            for index, row in enumerate(rows):
                values = (
                    row[0], row[1], row[2],
                    f"{row[3]} - {row[4]}", row[5], row[6],
                )
                for column, value in enumerate(values):
                    self.tableWidget.setItem(
                        index, column,
                        QTableWidgetItem("" if value is None else str(value)),
                    )
            self.tableWidget.resizeColumnsToContents()
            self.filter_requests(self.lineEdit_search.text())
            self.clear_details()
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load requests:\n{error}")
        finally:
            if conn:
                conn.close()

    def filter_requests(self, search_text):
        self.tableWidget.clearSelection()
        self.clear_details()
        filter_table_rows(
            self.tableWidget, search_text, self.search_controls.selected_columns()
        )

    def display_selected_request(self, row, _column):
        if row < 0 or row >= len(self.request_ids):
            return
        item = self.tableWidget.item(row, 0)
        request_id = int(item.text())
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT O.ORequestID, S.SatelliteName, G.GStationName,
                       CONVERT(VARCHAR(8), O.RequestStartTime, 108) + ' - ' +
                           CONVERT(VARCHAR(8), O.RequestEndTime, 108),
                       O.RequestDate,
                       U.UserName, O.TransmitterID, O.RequestNotes
                FROM dbo.ObservationRequests O
                INNER JOIN dbo.Satellite S ON S.SatelliteID = O.SatelliteID
                INNER JOIN dbo.GroundStation G ON G.GStationID = O.GStationID
                INNER JOIN dbo.Users U ON U.UserID = O.RequesterUserID
                WHERE O.ORequestID = ? AND O.GroundOperatorUserID = ?
                """,
                (request_id, self.user_id),
            )
            request = cursor.fetchone()
            if not request:
                return
            for widget, value in zip(
                (self.lineEdit, self.lineEdit_2, self.lineEdit_3, self.lineEdit_4,
                 self.lineEdit_5, self.lineEdit_6, self.lineEdit_7),
                request,
            ):
                widget.setText("" if value is None else str(value))
            self.textEditNotes.setPlainText("" if request[7] is None else str(request[7]))
            self.radioButton.setEnabled(True)
            self.radioButton_2.setEnabled(True)
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load request details:\n{error}")
        finally:
            if conn:
                conn.close()

    def decide_request(self, status):
        request_id_text = self.lineEdit.text().strip()
        if not request_id_text:
            return
        request_id = int(request_id_text)
        confirmation = QMessageBox.question(
            self, f"{status} Request",
            f"Do you want to {status.lower()} request #{request_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            self.radioButton.setChecked(False)
            self.radioButton_2.setChecked(False)
            return

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT O.RequestStartTime, O.RequestEndTime, O.RequestDate,
                       O.SatelliteID, O.GStationID, O.RequesterUserID,
                       T.CenterFrequency, T.Mode, T.TransmitterID, U.UserName
                FROM dbo.ObservationRequests O
                INNER JOIN dbo.SatelliteTransmitter T ON T.TransmitterID = O.TransmitterID
                INNER JOIN dbo.Users U ON U.UserID = O.RequesterUserID
                WHERE O.ORequestID = ? AND O.GroundOperatorUserID = ?
                  AND O.RequestStatus = 'Pending'
                """,
                (request_id, self.user_id),
            )
            request = cursor.fetchone()
            if not request:
                conn.rollback()
                QMessageBox.warning(self, "Request Processed", "This request is no longer pending.")
                self.load_pending_requests()
                return
            cursor.execute(
                """
                UPDATE dbo.ObservationRequests
                SET RequestStatus = ?
                WHERE ORequestID = ? AND GroundOperatorUserID = ?
                  AND RequestStatus = 'Pending'
                """,
                (status, request_id, self.user_id),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                QMessageBox.warning(self, "Request Processed", "This request was processed by another operator.")
                self.load_pending_requests()
                return

            if status == "Approved":
                cursor.execute(
                    """
                    INSERT INTO dbo.TrackingSession
                        (Frequency, Mode, StartTime, EndTime, TSDate,
                         SatelliteID, GStationID, Observer, ObservationRequestID)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request[6], request[7], request[0], request[1],
                        request[2], request[3], request[4],
                        request[9], request_id,
                    ),
                )
                cursor.execute(
                    """
                    UPDATE GS
                    SET TotalObservations = ISNULL(GS.TotalObservations, 0) + 1,
                        FutureObservations =
                        (
                            SELECT COUNT(*)
                            FROM dbo.TrackingSession TS
                            WHERE TS.GStationID = GS.GStationID
                              AND
                              (
                                  TS.TSDate > CONVERT(date, GETDATE())
                                  OR (TS.TSDate = CONVERT(date, GETDATE())
                                      AND TS.StartTime > CONVERT(time, GETDATE()))
                              )
                        )
                    FROM dbo.GroundStation GS
                    WHERE GS.GStationID = ?
                    """,
                    (request[4],),
                )
            conn.commit()
            QMessageBox.information(
                self, "Request Updated",
                "Request approved and tracking session established."
                if status == "Approved" else "Request rejected.",
            )
            self.load_pending_requests()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not update request:\n{error}")
        finally:
            if conn:
                conn.close()

    def clear_details(self):
        for widget in (self.lineEdit, self.lineEdit_2, self.lineEdit_3, self.lineEdit_4,
                       self.lineEdit_5, self.lineEdit_6, self.lineEdit_7):
            widget.clear()
        self.textEditNotes.clear()
        self.radioButton.setChecked(False)
        self.radioButton_2.setChecked(False)
        self.radioButton.setEnabled(False)
        self.radioButton_2.setEnabled(False)

    def go_back(self):
        self.close()
        if self.parent():
            self.parent().show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = SatelliteObservationRequestWindow(user_id=1)
    window.show()
    sys.exit(app.exec())
