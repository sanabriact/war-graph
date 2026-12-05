import tkinter
from tkinter import filedialog

# Opens the operating system file explorer so the user can pick a file.
# It lives in ui/ because Tkinter, like Pygame, is a graphical interface library:
# logic/ only receives the selected path.
class FileSelector:
    def __init__(self, title, fileTypes):
        self._title = title            # title of the file explorer window
        self._fileTypes = fileTypes    # list of (description, pattern), e.g. [("JSON", "*.json")]

    def getTitle(self):
        return self._title

    def setTitle(self, title):
        self._title = title

    def getFileTypes(self):
        return self._fileTypes

    def setFileTypes(self, fileTypes):
        self._fileTypes = fileTypes

    # Open the file explorer and return the path of the selected file, or "" if the user cancels.
    def selectFile(self):
        root = tkinter.Tk()
        root.withdraw()                     # hide the empty Tkinter main window
        root.attributes("-topmost", True)   # show the explorer above the Pygame window
        path = filedialog.askopenfilename(parent=root, title=self._title, filetypes=self._fileTypes)
        root.destroy()
        return path or ""                   # some platforms return () when cancelled