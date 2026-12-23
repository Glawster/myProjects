from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from .statusFrame import StatusMessage


class BaseFrame(QDialog):
    def __init__(self, parent=None, title="Base Frame", actionButtonText="Action"):
        super().__init__(parent)
        self.setWindowTitle(title)

        self.mainLayout = QVBoxLayout(self)
        self.contentLayout = QVBoxLayout()
        self.mainLayout.addLayout(self.contentLayout)

        self.createMainArea()

        self.statusMessage = StatusMessage(self)
        self.mainLayout.addWidget(self.statusMessage)

        buttonLayout = QHBoxLayout()
        self.mainLayout.addLayout(buttonLayout)

        actionButton = QPushButton(actionButtonText, self)
        actionButton.clicked.connect(self.onAction)
        buttonLayout.addWidget(actionButton)

        closeButton = QPushButton("Close", self)
        closeButton.clicked.connect(self.close)
        buttonLayout.addWidget(closeButton)

    def createMainArea(self):
        self.contentLayout.addWidget(
            QLabel("Override createMainArea() in your frame.", self)
        )

    def onAction(self):
        self.statusMessage.showMessage(
            "Override onAction() in your frame.",
            success=False,
        )
