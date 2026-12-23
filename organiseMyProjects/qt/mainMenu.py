from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

from .styleUtils import applyApplicationStyle


class MainMenu(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Main Menu")

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Main Menu", self))

        exitButton = QPushButton("Exit", self)
        exitButton.clicked.connect(self.close)
        layout.addWidget(exitButton)


def mainMenu():
    app = QApplication.instance() or QApplication([])
    applyApplicationStyle(app)
    window = MainMenu()
    window.show()
    app.exec()


if __name__ == "__main__":
    mainMenu()
