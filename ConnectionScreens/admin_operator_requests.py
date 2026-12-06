import os
import sys

from PyQt6 import QtWidgets, uic
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QListWidgetItem, QMessageBox
import pyodbc

from db_connection import get_connection, load_ui


class AdminOperatorRequestsWindow(QtWidgets.QMainWindow):
    def __init__(self, admin_id, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.parent_window = parent
        self.requests = {}
        self.current_request = None

        load_ui(uic, "Admin-OperatorRequests.UI", self)
        self.pushButton_refresh.clicked.connect(self.load_pending_requests)
        self.listWidget_requests.itemClicked.connect(self.display_request_details)
        self.pushButton_viewProof.clicked.connect(self.open_proof_document)
        self.pushButton_approve.clicked.connect(self.approve_request)
        self.pushButton_reject.clicked.connect(self.reject_request)
        self.pushButton_back.clicked.connect(self.go_back)
        self.clear_details()
        self.load_pending_requests()

    def load_pending_requests(self):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT AR.RequestID, AR.UserID,
                       COALESCE(NULLIF(U.FirstName, ''), U.UserName),
                       U.LastName, U.EmailAddress, R.RoleID, R.RoleName,
                       AR.Organization, AR.ProofDocuments, AR.RequestStatus
                FROM dbo.AffiliationRequest AR
                INNER JOIN dbo.Users U ON U.UserID = AR.UserID
                INNER JOIN dbo.[Role] R
                    ON LOWER(REPLACE(REPLACE(AR.RequestedRole, ' ', ''), '_', '')) =
                       LOWER(REPLACE(REPLACE(R.RoleName, ' ', ''), '_', ''))
                WHERE AR.RequestStatus = 'Pending'
                ORDER BY AR.RequestID
                """
            )
            rows = cursor.fetchall()
            self.listWidget_requests.clear()
            self.requests.clear()
            self.clear_details()

            for row in rows:
                request_id = int(row[0])
                request = {
                    "RequestID": request_id,
                    "UserID": row[1],
                    "FirstName": row[2],
                    "LastName": row[3],
                    "EmailAddress": row[4],
                    "RoleID": row[5],
                    "RoleName": row[6],
                    "Organization": row[7],
                    "ProofDocuments": row[8],
                    "RequestStatus": row[9],
                }
                self.requests[request_id] = request
                item = QListWidgetItem(
                    f"Request #{request_id} - {(row[2] or '')} {(row[3] or '')}".strip()
                )
                item.setData(Qt.ItemDataRole.UserRole, request_id)
                self.listWidget_requests.addItem(item)

            if not rows:
                self.listWidget_requests.addItem("No pending requests available.")
        except pyodbc.Error as error:
            QMessageBox.critical(self, "Database Error", f"Could not load requests:\n{error}")
        finally:
            if conn:
                conn.close()

    def clear_details(self):
        self.current_request = None
        for name in (
            "lineEdit_requestID", "lineEdit_userID", "lineEdit_userName",
            "lineEdit_email", "lineEdit_role", "lineEdit_organization",
            "lineEdit_status",
        ):
            getattr(self, name).clear()
        self.label_proofFile.setText("No request selected")
        self.pushButton_viewProof.setEnabled(False)
        self.pushButton_approve.setEnabled(False)
        self.pushButton_reject.setEnabled(False)

    def display_request_details(self, item):
        request_id = item.data(Qt.ItemDataRole.UserRole)
        request = self.requests.get(request_id)
        if not request:
            return
        self.current_request = request
        self.lineEdit_requestID.setText(str(request["RequestID"]))
        self.lineEdit_userID.setText(str(request["UserID"]))
        self.lineEdit_userName.setText(
            f"{request['FirstName'] or ''} {request['LastName'] or ''}".strip()
        )
        self.lineEdit_email.setText(request["EmailAddress"] or "")
        self.lineEdit_role.setText(request["RoleName"])
        self.lineEdit_organization.setText(request["Organization"] or "")
        self.lineEdit_status.setText(request["RequestStatus"] or "")
        proof_path = request["ProofDocuments"]
        self.label_proofFile.setText(
            os.path.basename(str(proof_path)) if proof_path else "No proof document submitted"
        )
        self.pushButton_viewProof.setEnabled(bool(proof_path))
        self.pushButton_approve.setEnabled(True)
        self.pushButton_reject.setEnabled(True)

    def open_proof_document(self):
        if not self.current_request:
            return
        proof_path = self.current_request["ProofDocuments"]
        if not proof_path or not os.path.isfile(str(proof_path)):
            QMessageBox.warning(self, "File Not Found", "The proof document could not be found.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(str(proof_path))))

    def _decide_request(self, status):
        if not self.current_request:
            return
        request_id = self.current_request["RequestID"]
        prompt = f"Are you sure you want to {status.lower()} this request?"
        if QMessageBox.question(
            self, f"Confirm {status}", prompt,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.AffiliationRequest
                SET RequestStatus = ?, AdminID = ?
                WHERE RequestID = ? AND RequestStatus = 'Pending'
                """,
                (status, self.admin_id, request_id),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                QMessageBox.warning(
                    self, "Already Processed",
                    "Another administrator has already processed this request.",
                )
                self.load_pending_requests()
                return

            if status == "Approved":
                cursor.execute(
                    """
                    IF NOT EXISTS
                    (
                        SELECT 1 FROM dbo.UserRole
                        WHERE UserID = ? AND RoleID = ?
                    )
                        INSERT INTO dbo.UserRole (UserID, RoleID) VALUES (?, ?)
                    """,
                    (
                        self.current_request["UserID"],
                        self.current_request["RoleID"],
                        self.current_request["UserID"],
                        self.current_request["RoleID"],
                    ),
                )
            conn.commit()
            QMessageBox.information(
                self, "Request Updated",
                "The request was approved and the role was granted."
                if status == "Approved" else "The request was rejected.",
            )
            self.load_pending_requests()
        except (pyodbc.Error, ValueError) as error:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Request Update Failed", str(error))
        finally:
            if conn:
                conn.close()

    def approve_request(self):
        self._decide_request("Approved")

    def reject_request(self):
        self._decide_request("Rejected")

    def go_back(self):
        if self.parent_window:
            self.parent_window.show()
        self.close()

    def closeEvent(self, event):
        if self.parent_window:
            self.parent_window.show()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AdminOperatorRequestsWindow(admin_id=1)
    window.show()
    sys.exit(app.exec())
