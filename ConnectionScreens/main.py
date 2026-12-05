import sys

from PyQt6 import QtWidgets
import resources_rc

from menu import MenuWindow


def main():
    app = QtWidgets.QApplication(sys.argv)
    window = MenuWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
