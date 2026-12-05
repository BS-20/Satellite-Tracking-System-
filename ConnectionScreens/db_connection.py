import os
from pathlib import Path

import pyodbc


PROJECT_ROOT = Path(__file__).resolve().parent.parent
UI_DIRECTORY = PROJECT_ROOT / "UI_Screens"

CONNECTION_STRING = os.environ.get(
    "SATELLITE_TRACKING_CONNECTION_STRING",
    "Driver={ODBC Driver 17 for SQL Server};"
    r"Server=localhost\SQLEXPRESS;"
    "Database=SatelliteTrackingSystem_Rebuilt;"
    "Trusted_Connection=yes;",
)


def get_connection():
    return pyodbc.connect(CONNECTION_STRING)


def load_ui(uic, filename, window):
    ui_path = UI_DIRECTORY / filename
    if not ui_path.is_file():
        raise FileNotFoundError(f"UI screen was not found: {ui_path}")
    uic.loadUi(str(ui_path), window)


def get_user_roles(user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT R.RoleName
            FROM dbo.UserRole UR
            INNER JOIN dbo.[Role] R ON R.RoleID = UR.RoleID
            WHERE UR.UserID = ?
            ORDER BY R.RoleName
            """,
            (user_id,),
        )
        return {row[0] for row in cursor.fetchall()}
    finally:
        conn.close()


def user_has_role(cursor, user_id, role_name):
    cursor.execute(
        """
        SELECT 1
        FROM dbo.UserRole UR
        INNER JOIN dbo.[Role] R ON R.RoleID = UR.RoleID
        WHERE UR.UserID = ? AND R.RoleName = ?
        """,
        (user_id, role_name),
    )
    return cursor.fetchone() is not None
