"""Legacy entry point for the current role-based admin request screen."""

import sys
from pathlib import Path

from PyQt6 import QtWidgets

connection_screens = Path(__file__).resolve().parent / "Connection Screens"
sys.path.insert(0, str(connection_screens))

from admin_operator_requests import AdminOperatorRequestsWindow


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AdminOperatorRequestsWindow(admin_id=1)
    window.show()
    sys.exit(app.exec())
