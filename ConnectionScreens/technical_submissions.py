import sys

import pyodbc
from PyQt6 import QtWidgets, uic
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QListWidgetItem, QMessageBox

from db_connection import get_connection, load_ui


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
        self.label_userID.setText("Submitted By:")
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
                       TS.SStatus, TS.SubmittedByUserID, U.UserName
                FROM dbo.TechnicalSubmission TS
                LEFT JOIN dbo.Users U ON U.UserID = TS.SubmittedByUserID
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
            "lineEdit_status",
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
        self.lineEdit_userID.setText(str(record["SubmittedByUserID"] or ""))
        self.lineEdit_userName.setText(record["UserName"] or "")
        self.lineEdit_email.clear()
        self.lineEdit_role.setText(record["SubmissionType"] or "")
        self.lineEdit_organization.setText(
            str(record["SubmissionDate"] or "")
        )
        self.lineEdit_status.setText(record["SStatus"] or "")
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
        try:
            conn = get_connection()
            cursor = conn.cursor()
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
            QMessageBox.information(self, "Submission Updated", f"Submission {status.lower()}.")
            self.load_pending_submissions()
        except pyodbc.Error as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not update submission:\n{error}")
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
