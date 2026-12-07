import sys
import secrets
import string

import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QListWidgetItem, QMessageBox

from db_connection import get_connection, load_ui


def _generate_satellite_id(cursor):
    """Generate an unused SatNOGS-style ID: AAAA-0000-0000-0000-0000."""
    for _attempt in range(20):
        prefix = "".join(secrets.choice(string.ascii_uppercase) for _ in range(4))
        groups = [
            "".join(secrets.choice(string.digits) for _ in range(4))
            for _group in range(4)
        ]
        satellite_id = f"{prefix}-" + "-".join(groups)
        cursor.execute(
            """
            SELECT TOP (1) ExistingID.SatelliteID
            FROM
            (
                SELECT SatelliteID
                FROM dbo.Satellite WITH (UPDLOCK, HOLDLOCK)
                WHERE SatelliteID = ?
                UNION ALL
                SELECT SatelliteID
                FROM dbo.Satellite_Temp WITH (UPDLOCK, HOLDLOCK)
                WHERE SatelliteID = ?
            ) ExistingID
            """,
            (satellite_id, satellite_id),
        )
        if cursor.fetchone() is None:
            return satellite_id
    raise RuntimeError("Could not generate an unused satellite ID. Please approve again.")


class TechnicalSubmissionReviewWindow(QtWidgets.QMainWindow):
    def __init__(self, admin_id, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.parent_window = parent
        self.submissions = {}
        self.current_submission = None
        load_ui(uic, "Admin-OperatorRequests.UI", self)
        self.label_heading.setText("TECHNICAL SUBMISSIONS")
        self.label_subheading.setText("Review satellite and ground-station submissions")
        self.panelTitle.setText("Pending Submissions")
        self.label_requestID.setText("Submission ID:")
        self.label_userID.setText("Submitted By (User ID):")
        self.label_userName.setText("Submitted By:")
        self.label_role.setText("Submission Type:")
        self.label_organization.setText("Submission Date:")
        self.label_proof.setText("Status:")
        self.pushButton_viewProof.hide()
        self.label_proofFile.setText("Select a submission")
        self.pushButton_refresh.clicked.connect(self.load_pending_submissions)
        self.listWidget_requests.itemClicked.connect(self.display_submission)
        self.pushButton_approve.clicked.connect(lambda: self.decide_submission("Approved"))
        self.pushButton_reject.clicked.connect(lambda: self.decide_submission("Rejected"))
        self.pushButton_back.clicked.connect(self.go_back)
        self.clear_details()
        self.load_pending_submissions()

    def load_pending_submissions(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT TS.SubmissionID, TS.SubmissionType, TS.SubmissionDate,
                       TS.SStatus, TS.SubmittedByUserID, U.UserName,
                       U.EmailAddress, S.SatelliteName, G.GStationName
                FROM dbo.TechnicalSubmission TS
                LEFT JOIN dbo.Users U ON U.UserID = TS.SubmittedByUserID
                LEFT JOIN dbo.Satellite S ON S.SubmissionID = TS.SubmissionID
                LEFT JOIN dbo.GroundStation G ON G.SubmissionID = TS.SubmissionID
                WHERE TS.SStatus = 'Pending'
                ORDER BY TS.SubmissionDate, TS.SubmissionID
                """
            )
            rows = cursor.fetchall()
            self.listWidget_requests.clear()
            self.submissions.clear()
            self.clear_details()
            for row in rows:
                submission_id = int(row[0])
                record = {
                    "SubmissionID": submission_id,
                    "SubmissionType": row[1],
                    "SubmissionDate": row[2],
                    "SStatus": row[3],
                    "SubmittedByUserID": row[4],
                    "UserName": row[5],
                    "EmailAddress": row[6],
                    "SatelliteName": row[7],
                    "GroundStationName": row[8],
                }
                self.submissions[submission_id] = record
                item = QListWidgetItem(
                    f"Submission #{submission_id} - {row[1] or 'Submission'} - {row[5] or 'Unknown user'}"
                )
                item.setData(Qt.ItemDataRole.UserRole, submission_id)
                self.listWidget_requests.addItem(item)
            if not rows:
                self.listWidget_requests.addItem("No pending submissions available.")
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load submissions:\n{error}")
        finally:
            if conn:
                conn.close()

    def clear_details(self):
        self.current_submission = None
        for name in (
            "lineEdit_requestID", "lineEdit_userID", "lineEdit_userName",
            "lineEdit_email", "lineEdit_role", "lineEdit_organization",
            "lineEdit_assetName", "lineEdit_status",
        ):
            getattr(self, name).clear()
        self.label_proofFile.setText("Select a submission")
        self.pushButton_approve.setEnabled(False)
        self.pushButton_reject.setEnabled(False)

    def display_submission(self, item):
        submission_id = item.data(Qt.ItemDataRole.UserRole)
        record = self.submissions.get(submission_id)
        if not record:
            return
        self.current_submission = record
        self.lineEdit_requestID.setText(str(record["SubmissionID"]))
        self.lineEdit_userID.setText(str(record["SubmittedByUserID"] or "Not provided"))
        self.lineEdit_userName.setText(record["UserName"] or "Not provided")
        self.lineEdit_email.setText(record["EmailAddress"] or "Not provided")
        self.lineEdit_role.setText(record["SubmissionType"] or "Not provided")
        self.lineEdit_organization.setText(str(record["SubmissionDate"] or "Not provided"))
        submission_type = str(record["SubmissionType"] or "").strip().lower()
        if submission_type == "satellite":
            self.label_assetName.setText("Satellite Name:")
            asset_name = record["SatelliteName"]
        elif submission_type in {"groundstation", "ground station"}:
            self.label_assetName.setText("Ground Station Name:")
            asset_name = record["GroundStationName"]
        else:
            self.label_assetName.setText("Submitted Item:")
            asset_name = None
        self.lineEdit_assetName.setText(asset_name or "Not provided")
        self.lineEdit_status.setText(record["SStatus"] or "Not provided")
        self.pushButton_approve.setEnabled(True)
        self.pushButton_reject.setEnabled(True)

    def decide_submission(self, status):
        if not self.current_submission:
            return
        submission_id = self.current_submission["SubmissionID"]
        if QMessageBox.question(
            self, f"{status} Submission",
            f"Do you want to mark submission #{submission_id} as {status.lower()}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        conn = None
        generated_id = None
        generated_station_id = None
        is_satellite = False
        is_ground_station = False
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT SubmissionType
                FROM dbo.TechnicalSubmission WITH (UPDLOCK, HOLDLOCK)
                WHERE SubmissionID = ? AND SStatus = 'Pending'
                """,
                (submission_id,),
            )
            submission = cursor.fetchone()
            if not submission:
                conn.rollback()
                QMessageBox.warning(self, "Already Processed", "This submission is no longer pending.")
                self.load_pending_submissions()
                return

            is_satellite = str(submission[0] or "").strip().lower() == "satellite"
            is_ground_station = str(submission[0] or "").strip().lower() in {"groundstation", "ground station"}
            if status == "Approved" and is_satellite:
                cursor.execute(
                    "SELECT SatelliteID FROM dbo.Satellite WHERE SubmissionID = ?",
                    (submission_id,),
                )
                if cursor.fetchone() is None:
                    conn.rollback()
                    QMessageBox.critical(
                        self, "Missing Satellite Data",
                        "This submission has no associated satellite record, so it cannot be approved.",
                    )
                    self.load_pending_submissions()
                    return

                generated_id = _generate_satellite_id(cursor)
                cursor.execute(
                    "UPDATE dbo.Satellite SET SatelliteID = ? WHERE SubmissionID = ?",
                    (generated_id, submission_id),
                )
                if cursor.rowcount != 1:
                    conn.rollback()
                    QMessageBox.warning(
                        self, "Satellite Not Updated",
                        "The satellite ID could not be assigned. The submission remains pending.",
                    )
                    self.load_pending_submissions()
                    return

            if status == "Approved" and is_ground_station:
                cursor.execute(
                    "SELECT GStationID FROM dbo.GroundStation WHERE SubmissionID = ?",
                    (submission_id,),
                )
                if cursor.fetchone() is None:
                    conn.rollback()
                    QMessageBox.critical(
                        self, "Missing Ground Station Data",
                        "This submission has no associated ground station record, so it cannot be approved.",
                    )
                    self.load_pending_submissions()
                    return

                # Allocate from the live database under an exclusive table lock,
                # so concurrent approvals cannot receive the same numeric ID.
                cursor.execute(
                    """
                    SELECT MAX(TRY_CONVERT(DECIMAL(20, 0), GStationID))
                    FROM dbo.GroundStation WITH (TABLOCKX, HOLDLOCK)
                    WHERE TRY_CONVERT(DECIMAL(20, 0), GStationID) IS NOT NULL
                    """
                )
                maximum_station_id = cursor.fetchone()[0]
                next_station_id = int(maximum_station_id or 0) + 1
                if next_station_id > 99999999999999999999:
                    raise RuntimeError("No numeric ground station IDs remain in the supported range.")
                generated_station_id = str(next_station_id)
                cursor.execute(
                    "UPDATE dbo.GroundStation SET GStationID = ? WHERE SubmissionID = ?",
                    (generated_station_id, submission_id),
                )
                if cursor.rowcount != 1:
                    conn.rollback()
                    QMessageBox.warning(
                        self, "Ground Station Not Updated",
                        "The ground station ID could not be assigned. The submission remains pending.",
                    )
                    self.load_pending_submissions()
                    return

            cursor.execute(
                """
                UPDATE dbo.TechnicalSubmission
                SET SStatus = ?, AdminID = ?
                WHERE SubmissionID = ? AND SStatus = 'Pending'
                """,
                (status, self.admin_id, submission_id),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                QMessageBox.warning(self, "Already Processed", "This submission is no longer pending.")
                self.load_pending_submissions()
                return
            conn.commit()
            message = f"Submission {status.lower()}."
            if status == "Approved" and is_satellite:
                message += f" Generated Satellite ID: {generated_id}"
            if status == "Approved" and is_ground_station:
                message += f" Generated Ground Station ID: {generated_station_id}"
            QMessageBox.information(self, "Submission Updated", message)
            self.load_pending_submissions()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not update submission:\n{error}")
        except RuntimeError as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "ID Generation Failed", str(error))
        finally:
            if conn:
                conn.close()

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
    window = TechnicalSubmissionReviewWindow(admin_id=1)
    window.show()
    sys.exit(app.exec())
