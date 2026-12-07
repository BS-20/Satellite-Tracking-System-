import sys
from html import escape

import pyodbc
from PyQt6 import QtCore, QtWidgets, uic
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFileDialog, QFormLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QHBoxLayout,
)

from db_connection import get_connection, get_user_roles, load_ui
from column_search import ColumnSearchControls, filter_table_rows


class DatabaseViewWindow(QDialog):
    TABLES = {
        "Satellite": "Satellite Information",
        "SatelliteTransmitter": "Transmitter Information",
        "GroundStation": "Ground Station Information",
        "Antennas": "Antenna Information",
        "ObservationRequests": "Observation Requests",
        "TrackingSession": "Tracking Sessions",
        "Users": "User Accounts",
    }

    def __init__(self, table_name, window_title=None, parent=None):
        super().__init__(parent)
        if table_name not in self.TABLES:
            raise ValueError("This table is not available in the data viewer.")
        self.table_name = table_name
        self.setWindowTitle(window_title or self.TABLES[table_name])
        self.resize(1100, 650)
        layout = QVBoxLayout(self)
        heading = QLabel(self.windowTitle())
        heading.setStyleSheet("font-size: 20px; font-weight: bold; padding: 8px;")
        layout.addWidget(heading)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search selected fields...")
        layout.addWidget(self.search_input)
        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)
        self.search_controls = ColumnSearchControls(self.search_input, self.table)
        self.search_controls.changed.connect(
            lambda: self.filter_rows(self.search_input.text())
        )
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)
        self.load_data()

    def filter_rows(self, search_text):
        filter_table_rows(
            self.table, search_text, self.search_controls.selected_columns()
        )

    def load_data(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            queries = {
                "Satellite": """
                    SELECT S.* FROM dbo.Satellite S
                    INNER JOIN dbo.TechnicalSubmission TS ON TS.SubmissionID = S.SubmissionID
                    WHERE TS.SStatus IN ('Approved', 'Imported')
                """,
                "GroundStation": """
                    SELECT G.* FROM dbo.GroundStation G
                    INNER JOIN dbo.TechnicalSubmission TS ON TS.SubmissionID = G.SubmissionID
                    WHERE TS.SStatus IN ('Approved', 'Imported')
                """,
                "SatelliteTransmitter": """
                    SELECT T.* FROM dbo.SatelliteTransmitter T
                    INNER JOIN dbo.Satellite S ON S.SatelliteID = T.SatelliteID
                    INNER JOIN dbo.TechnicalSubmission TS ON TS.SubmissionID = S.SubmissionID
                    WHERE TS.SStatus IN ('Approved', 'Imported')
                """,
                "Antennas": "SELECT * FROM dbo.Antennas",
                "ObservationRequests": "SELECT * FROM dbo.ObservationRequests",
                "TrackingSession": "SELECT * FROM dbo.TrackingSession",
                "Users": "SELECT UserID, UserName, FirstName, LastName, EmailAddress FROM dbo.Users",
            }
            cursor.execute(queries[self.table_name])
            columns = [column[0] for column in cursor.description]
            rows = cursor.fetchall()
            self.table.setColumnCount(len(columns))
            self.table.setRowCount(len(rows))
            self.table.setHorizontalHeaderLabels(columns)
            self.search_controls.set_columns(columns)
            for row_index, row in enumerate(rows):
                for column_index, value in enumerate(row):
                    self.table.setItem(
                        row_index, column_index,
                        QTableWidgetItem("NULL" if value is None else str(value)),
                    )
            self.table.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.ResizeToContents
            )
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not retrieve data:\n{error}")
        finally:
            if conn:
                conn.close()


class OperatorRequestWindow(QDialog):
    def __init__(self, user_id, parent_dashboard, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.parent_dashboard = parent_dashboard
        self.proof_file_path = None
        self.setWindowTitle("Operator Sign-Up Request")
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Apply for an operator role"))
        form = QFormLayout()
        self.role_combo = QComboBox()
        self.organization_input = QLineEdit()
        self.organization_input.setPlaceholderText("Enter your organization")
        self.file_label = QLabel("No file selected")
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self.browse_file)
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(browse_button)
        form.addRow("Requested Role:", self.role_combo)
        form.addRow("Organization:", self.organization_input)
        form.addRow("Proof Document:", file_layout)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        self.submit_button = QPushButton("Submit Request")
        self.cancel_button = QPushButton("Cancel")
        self.submit_button.clicked.connect(self.submit_request)
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.submit_button)
        buttons.addWidget(self.cancel_button)
        layout.addLayout(buttons)
        self.load_available_roles()

    def load_available_roles(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT R.RoleName,
                       CASE
                           WHEN EXISTS
                           (
                               SELECT 1 FROM dbo.UserRole UR
                               WHERE UR.UserID = ? AND UR.RoleID = R.RoleID
                           ) THEN 'Active'
                           WHEN EXISTS
                           (
                               SELECT 1 FROM dbo.AffiliationRequest AR
                               WHERE AR.UserID = ?
                                 AND LOWER(REPLACE(REPLACE(LTRIM(RTRIM(AR.RequestedRole)), ' ', ''), '_', '')) =
                                     LOWER(REPLACE(REPLACE(R.RoleName, ' ', ''), '_', ''))
                                 AND AR.RequestStatus = 'Pending'
                           ) THEN 'Pending'
                           WHEN EXISTS
                           (
                               SELECT 1
                               FROM dbo.UserRole UR
                               INNER JOIN dbo.[Role] ExistingRole ON ExistingRole.RoleID = UR.RoleID
                               WHERE UR.UserID = ?
                                 AND ExistingRole.RoleName IN ('SatelliteOperator', 'GroundStationOperator')
                                 AND ExistingRole.RoleName <> R.RoleName
                           ) OR EXISTS
                           (
                               SELECT 1
                               FROM dbo.AffiliationRequest AR
                               WHERE AR.UserID = ? AND AR.RequestStatus = 'Pending'
                                 AND LOWER(REPLACE(REPLACE(LTRIM(RTRIM(AR.RequestedRole)), ' ', ''), '_', ''))
                                     IN ('satelliteoperator', 'groundstationoperator')
                                 AND LOWER(REPLACE(REPLACE(LTRIM(RTRIM(AR.RequestedRole)), ' ', ''), '_', ''))
                                     <> LOWER(REPLACE(REPLACE(R.RoleName, ' ', ''), '_', ''))
                           ) THEN 'Locked'
                           ELSE 'Available'
                       END AS RoleState
                FROM dbo.[Role] R
                WHERE R.RoleName IN ('SatelliteOperator', 'GroundStationOperator')
                ORDER BY CASE R.RoleName
                    WHEN 'SatelliteOperator' THEN 1
                    WHEN 'GroundStationOperator' THEN 2
                    ELSE 3 END
                """,
                (self.user_id, self.user_id, self.user_id, self.user_id),
            )
            self.role_combo.clear()
            available_indices = []
            for role_name, role_state in cursor.fetchall():
                label = (
                    "Satellite Operator" if role_name == "SatelliteOperator"
                    else "Ground Station Operator"
                )
                if role_state == "Pending":
                    label += " (Request pending)"
                elif role_state == "Active":
                    label += " (Already approved)"
                elif role_state == "Locked":
                    label += " (Another operator role is pending or approved)"
                self.role_combo.addItem(label, role_name)
                index = self.role_combo.count() - 1
                if role_state == "Available":
                    available_indices.append(index)
                else:
                    item = self.role_combo.model().item(index)
                    if item is not None:
                        item.setFlags(item.flags() & ~QtCore.Qt.ItemFlag.ItemIsEnabled)

            self.submit_button.setEnabled(bool(available_indices))
            if not self.role_combo.count():
                self.role_combo.addItem("No roles available to request")
            elif available_indices:
                self.role_combo.setCurrentIndex(available_indices[0])
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load roles:\n{error}")
        finally:
            if conn:
                conn.close()

    def browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Proof Document", "",
            "Documents (*.pdf *.png *.jpg *.jpeg *.doc *.docx)",
        )
        if file_path:
            self.proof_file_path = file_path
            self.file_label.setText(file_path.split("/")[-1].split("\\")[-1])

    def submit_request(self):
        requested_role = self.role_combo.currentData()
        organization = self.organization_input.text().strip()
        if requested_role is None or not organization:
            QMessageBox.warning(self, "Missing Information", "Select a role and enter your organization.")
            return
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT CASE WHEN EXISTS
                (
                    SELECT 1
                    FROM dbo.UserRole UR
                    INNER JOIN dbo.[Role] R ON R.RoleID = UR.RoleID
                    WHERE UR.UserID = ?
                      AND R.RoleName IN ('SatelliteOperator', 'GroundStationOperator')
                ) OR EXISTS
                (
                    SELECT 1 FROM dbo.AffiliationRequest AR
                    WHERE AR.UserID = ?
                      AND LOWER(REPLACE(REPLACE(LTRIM(RTRIM(AR.RequestedRole)), ' ', ''), '_', ''))
                          IN ('satelliteoperator', 'groundstationoperator')
                      AND AR.RequestStatus IN ('Pending', 'Approved')
                ) THEN 1 ELSE 0 END
                """,
                (self.user_id, self.user_id),
            )
            if cursor.fetchone()[0]:
                conn.rollback()
                QMessageBox.warning(
                    self, "Request Already Exists",
                    "Each account can have one operator role. You already have an approved operator role or a pending operator application.",
                )
                self.load_available_roles()
                return
            cursor.execute(
                """
                INSERT INTO dbo.AffiliationRequest
                    (UserID, RequestedRole, Organization, ProofDocuments, RequestStatus)
                VALUES (?, ?, ?, ?, 'Pending')
                """,
                (self.user_id, requested_role, organization, self.proof_file_path),
            )
            conn.commit()
            QMessageBox.information(self, "Success", "Your operator request has been submitted.")
            self.parent_dashboard.refresh_dashboard()
            self.accept()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not submit request:\n{error}")
        finally:
            if conn:
                conn.close()


class ViewDataWindow(QtWidgets.QMainWindow):
    OPERATOR_ROLES = ("SatelliteOperator", "GroundStationOperator")
    ROLE_LABELS = {
        "SatelliteOperator": "Satellite Operator",
        "GroundStationOperator": "Ground Station Operator",
    }
    SCREEN_FILES = {
        "user": "View_data-UI.ui",
        "satellite_operator": "View_data_satellite_operator.ui",
        "ground_station_operator": "View_data_ground_station_operator.ui",
    }

    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.data_windows = []
        self._screen_key = None
        self._account_roles = set()
        self._affiliation_requests = []
        self._technical_submissions = []
        self.operator_request_button = None
        self.refresh_dashboard()

    def refresh_dashboard(self):
        try:
            self._account_roles = get_user_roles(self.user_id)
            conn = get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT RequestedRole, RequestStatus, Organization, RequestID
                    FROM dbo.AffiliationRequest
                    WHERE UserID = ?
                    ORDER BY RequestID DESC
                    """,
                    (self.user_id,),
                )
                self._affiliation_requests = cursor.fetchall()
                self._technical_submissions = []
                has_submitter_column = cursor.execute(
                    "SELECT COL_LENGTH('dbo.TechnicalSubmission', 'SubmittedByUserID')"
                ).fetchone()[0]
                if has_submitter_column is not None:
                    cursor.execute(
                        """
                        SELECT SubmissionID, SubmissionType, SubmissionDate, SStatus
                        FROM dbo.TechnicalSubmission
                        WHERE SubmittedByUserID = ?
                        ORDER BY SubmissionID DESC
                        """,
                        (self.user_id,),
                    )
                    self._technical_submissions = cursor.fetchall()
            finally:
                conn.close()
        except pyodbc.Error as error:
            QMessageBox.warning(self, "Status Check Failed", f"Could not refresh account status:\n{error}")
            return

        if "SatelliteOperator" in self._account_roles:
            screen_key = "satellite_operator"
        elif "GroundStationOperator" in self._account_roles:
            screen_key = "ground_station_operator"
        else:
            # Pending and rejected requests remain on the regular-user screen;
            # their state is visible in the account-status panel.
            screen_key = "user"
        if screen_key != self._screen_key:
            old_central_widget = self.takeCentralWidget()
            load_ui(uic, self.SCREEN_FILES[screen_key], self)
            if old_central_widget is not None:
                old_central_widget.deleteLater()
            self._screen_key = screen_key
            self._connect_screen_actions()
        self._update_account_status()
        self._update_screen_permissions()
        if self._screen_key != "user":
            both_roles = set(self.OPERATOR_ROLES).issubset(self._account_roles)
            self.label_main_title.setText(
                "OPERATOR DASHBOARD" if both_roles else
                "SATELLITE OPERATOR DASHBOARD" if "SatelliteOperator" in self._account_roles else
                "GROUND STATION OPERATOR DASHBOARD"
            )

    # Kept for the operator dashboard's existing home-navigation callback.
    def check_user_status(self):
        self.refresh_dashboard()

    def _connect_screen_actions(self):
        self.btn_view_sat.clicked.connect(lambda: self.show_database_table("Satellite"))
        self.btn_view_trans.clicked.connect(
            lambda: self.show_database_table(
                "Antennas" if self._screen_key == "ground_station_operator"
                else "SatelliteTransmitter"
            )
        )
        self.btn_view_gs.clicked.connect(lambda: self.show_database_table("GroundStation"))
        if self._screen_key == "user":
            self.operator_request_button = self.findChild(QPushButton, "btn_apply_op")
            if self.operator_request_button is None:
                raise AttributeError("View_data-UI.ui is missing its operator-role request button.")
            self.operator_request_button.clicked.connect(self.open_operator_request)
        self.btn_refresh_status.clicked.connect(self.refresh_dashboard)
        self.btn_logout.clicked.connect(self.go_back)
        self.btn_tracking_sessions.clicked.connect(self.open_tracking_sessions)
        if self._screen_key == "user":
            return
        self.btn_add_sat.clicked.connect(self.submit_satellite)
        self.btn_add_trans.clicked.connect(self.submit_transmitter)
        self.btn_req_obs.clicked.connect(self.open_observation_request)
        self.btn_add_gs.clicked.connect(self.submit_ground_station)
        self.btn_accept_obs.clicked.connect(self.open_observation_reviews)

    def _latest_request_states(self):
        latest = {}
        for role_name, request_status, _organization, _request_id in self._affiliation_requests:
            normalized = str(role_name or "").strip().replace(" ", "").replace("_", "").lower()
            role_key = {
                "satelliteoperator": "SatelliteOperator",
                "groundstationoperator": "GroundStationOperator",
            }.get(normalized)
            if role_key and role_key not in latest:
                latest[role_key] = str(request_status or "Unknown").strip().title()
        return latest

    def _update_account_status(self):
        active_roles = [
            self.ROLE_LABELS[role]
            for role in self.OPERATOR_ROLES
            if role in self._account_roles
        ]
        latest_states = self._latest_request_states()
        status_colors = {
            "approved": ("#176B36", "#DDF3E4"),
            "pending": ("#8A5A00", "#FFF0C2"),
            "rejected": ("#A12B2B", "#F9DDDD"),
        }

        def badge(status):
            label = escape(str(status or "Unknown").strip().upper())
            color, background = status_colors.get(
                str(status or "").strip().lower(), ("#596579", "#E7EBF0")
            )
            return (
                f'<span style="color:{color}; background-color:{background}; '
                f'font-weight:bold; padding:3px 7px">{label}</span>'
            )

        def card(title, rows):
            if not rows:
                rows = ['<span style="color:#596579; font-weight:bold">NONE</span>']
            body = "".join(
                f'<tr><td style="padding:5px 3px">{row}</td></tr>'
                for row in rows
            )
            return (
                '<table width="100%" cellspacing="0" cellpadding="0" '
                'style="margin-bottom:8px"><tr>'
                '<td width="5" bgcolor="#506B8A"></td>'
                '<td bgcolor="#FFFFFF" style="border:1px solid #D9E0E8; padding:8px">'
                f'<b style="color:#26374A">{escape(title)}</b>'
                '<table width="100%" cellspacing="0" cellpadding="0">'
                f'{body}</table></td></tr></table>'
            )

        role_rows = [
            f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
            f'<td>{escape(role)}</td><td align="right">{badge("Approved")}</td>'
            '</tr></table>'
            for role in active_roles
        ]
        application_rows = [
            f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
            f'<td>{escape(self.ROLE_LABELS[role])}</td>'
            f'<td align="right">{badge(latest_states[role])}</td></tr></table>'
            for role in self.OPERATOR_ROLES if role in latest_states
        ]
        submission_rows = [
            f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
            f'<td>#{escape(str(submission_id))}  '
            f'{escape(str(submission_type or "Submission"))}</td>'
            f'<td align="right">{badge(status or "Unknown")}</td></tr></table>'
            for submission_id, submission_type, _submission_date, status
            in self._technical_submissions[:8]
        ]
        content = "".join((
            card("APPROVED OPERATOR ROLES", role_rows),
            card("OPERATOR APPLICATIONS", application_rows),
            card("TECHNICAL SUBMISSIONS", submission_rows),
        ))
        self.textBrowser_status.setHtml(
            '<html><body style="font-family:Arial; font-size:10pt; margin:2px">'
            f'{content}</body></html>'
        )

    def _update_screen_permissions(self):
        latest_states = self._latest_request_states()
        has_active_role = bool(self._account_roles.intersection(self.OPERATOR_ROLES))
        has_pending_application = any(
            latest_states.get(role) == "Pending" for role in self.OPERATOR_ROLES
        )
        if self.operator_request_button is not None:
            self.operator_request_button.setText("APPLY FOR OPERATOR ROLE")
            self.operator_request_button.setEnabled(
                not has_active_role and not has_pending_application
            )
        self.btn_tracking_sessions.setVisible(
            bool(self._account_roles.intersection(self.OPERATOR_ROLES))
        )
        if self._screen_key == "user":
            return
        self.btn_add_sat.setVisible("SatelliteOperator" in self._account_roles)
        self.btn_add_trans.setVisible("SatelliteOperator" in self._account_roles)
        self.btn_req_obs.setVisible("SatelliteOperator" in self._account_roles)
        self.btn_add_gs.setVisible("GroundStationOperator" in self._account_roles)
        self.btn_accept_obs.setVisible("GroundStationOperator" in self._account_roles)

    def show_database_table(self, table_name):
        window = DatabaseViewWindow(table_name, parent=self)
        self.data_windows.append(window)
        window.exec()
        self.data_windows.remove(window)

    def open_operator_request(self):
        self.request_window = OperatorRequestWindow(self.user_id, self, self)
        self.request_window.exec()

    def open_tracking_sessions(self):
        from tracking_sessions import TrackingSessionsWindow

        operator_roles = self._account_roles.intersection(self.OPERATOR_ROLES)
        self.sessions_window = TrackingSessionsWindow(
            self.user_id, operator_roles, self
        )
        self.sessions_window.show()

    def _run_submission_dialog(self, dialog_class):
        self.submission_window = dialog_class(self.user_id, self)
        if self.submission_window.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_dashboard()

    def submit_satellite(self):
        from operator_dashboards import SatelliteSubmissionDialog
        self._run_submission_dialog(SatelliteSubmissionDialog)

    def submit_transmitter(self):
        from operator_dashboards import TransmitterSubmissionDialog
        self._run_submission_dialog(TransmitterSubmissionDialog)

    def submit_ground_station(self):
        from operator_dashboards import GroundStationSubmissionDialog
        self._run_submission_dialog(GroundStationSubmissionDialog)

    def open_observation_request(self):
        from observation_requests import SatelliteObservationRequestWindow
        self.observation_window = SatelliteObservationRequestWindow(self.user_id, self)
        self.observation_window.exec()

    def open_observation_reviews(self):
        from observation_requests import GroundStationRequestReviewWindow
        self.observation_review_window = GroundStationRequestReviewWindow(self.user_id, self)
        self.observation_review_window.show()

    def go_back(self):
        self.close()
        if self.parent():
            self.parent().show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = ViewDataWindow(user_id=1)
    window.show()
    sys.exit(app.exec())
