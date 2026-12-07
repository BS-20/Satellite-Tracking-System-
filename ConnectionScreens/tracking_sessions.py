import sys

import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidgetItem, QMessageBox

from db_connection import get_connection, load_ui, user_has_role
from column_search import ColumnSearchControls, filter_table_rows


class TrackingSessionsWindow(QtWidgets.QMainWindow):
    def __init__(self, user_id=None, role_name=None, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.role_name = role_name
        load_ui(uic, "TrackingSessions.ui", self)
        self.lineEdit_search.setPlaceholderText("Search selected fields...")
        self.tableWidget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tableWidget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.search_controls = ColumnSearchControls(self.lineEdit_search, self.tableWidget)
        self.search_controls.changed.connect(
            lambda: self.filter_rows(self.lineEdit_search.text())
        )
        self.load_sessions()

    def load_sessions(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            query = """
                SELECT TS.TrackingID, TS.TSDate, TS.StartTime, TS.EndTime,
                       TS.Frequency, TS.Mode, S.SatelliteName,
                       G.GStationName, TS.Observer
                FROM dbo.TrackingSession TS
                INNER JOIN dbo.Satellite S ON S.SatelliteID = TS.SatelliteID
                INNER JOIN dbo.GroundStation G ON G.GStationID = TS.GStationID
            """
            roles = (
                {self.role_name} if isinstance(self.role_name, str)
                else set(self.role_name or ())
            )
            filters = []
            params = []
            if self.user_id is not None and "SatelliteOperator" in roles:
                query += """
                    LEFT JOIN dbo.ObservationRequests O
                        ON O.ORequestID = TS.ObservationRequestID
                """
                filters.append("O.RequesterUserID = ?")
                params.append(self.user_id)
            if self.user_id is not None and "GroundStationOperator" in roles:
                query += """
                    LEFT JOIN dbo.TechnicalSubmission Sub
                        ON Sub.SubmissionID = G.SubmissionID
                """
                filters.append("Sub.SubmittedByUserID = ?")
                params.append(self.user_id)
            if filters:
                query += " WHERE (" + " OR ".join(filters) + ")"
            query += " ORDER BY TS.TSDate DESC, TS.StartTime DESC"
            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            self.tableWidget.setColumnCount(9)
            self.tableWidget.setHorizontalHeaderLabels(
                ["Tracking ID", "Date", "Start", "End", "Frequency", "Mode",
                 "Satellite", "Ground Station", "Observer"]
            )
            self.search_controls.set_columns(
                ["Tracking ID", "Date", "Start", "End", "Frequency", "Mode",
                 "Satellite", "Ground Station", "Observer"]
            )
            self.tableWidget.setRowCount(len(rows))
            for row_index, row in enumerate(rows):
                for column, value in enumerate(row):
                    self.tableWidget.setItem(
                        row_index, column,
                        QTableWidgetItem("" if value is None else str(value)),
                    )
            self.tableWidget.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.ResizeToContents
            )
            self.filter_rows(self.lineEdit_search.text())
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load tracking sessions:\n{error}")
        finally:
            if conn:
                conn.close()

    def filter_rows(self, search_text):
        filter_table_rows(
            self.tableWidget, search_text, self.search_controls.selected_columns()
        )


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = TrackingSessionsWindow()
    window.show()
    sys.exit(app.exec())
