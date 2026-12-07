"""English in-app guides using the existing Qt widgets."""

from pathlib import Path
import re

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QListWidget, QTextBrowser, QVBoxLayout


class HelpDialog(QDialog):
    def __init__(self, parent, title, sections):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(740, 490)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.topics = QListWidget()
        self.topics.setAccessibleName("Help topics")
        self.topics.setFixedWidth(185)
        self.topics.addItems([heading for heading, _ in sections])
        self.content = QTextBrowser()
        self.content.setAccessibleName("Help instructions")
        row.addWidget(self.topics)
        row.addWidget(self.content, stretch=1)
        layout.addLayout(row)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        layout.addWidget(close)

        def display(index):
            if index >= 0:
                heading, text = sections[index]
                self.content.setMarkdown(f"# {heading}\n\n{text}")

        self.topics.currentRowChanged.connect(display)
        self.topics.setCurrentRow(0)


def read_help(path):
    chapters = re.split(r"^## [0-9]+\. (.+)$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
    return tuple((title.strip(), content.strip()) for title, content in zip(chapters[1::2], chapters[2::2], strict=True))


MAIN_HELP = read_help(Path(__file__).with_name("INPULSE_EXTENDED_HELP_EN.md"))
