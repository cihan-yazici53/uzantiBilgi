import wx
import globalVars
from .manager import Manager
import api
import globalPluginHandler
import gui
import ui
from scriptHandler import script
from .dialog import LookupDialog, TITLE, UI

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    dialog = None
    def __init__(self):
        super().__init__()
        self.tools = gui.mainFrame.sysTrayIcon.toolsMenu
        self.menu = wx.Menu()
        self.item = self.menu.Append(wx.ID_ANY, UI["query"].replace("&", "") + "…")
        self.menu.Bind(wx.EVT_MENU, self.open, self.item)
        self.manager = None if globalVars.appArgs.secure else Manager(self.menu)
        self.head = self.tools.AppendSubMenu(self.menu, TITLE)

    @script(description=UI["script"], category=TITLE)
    def script_openLookup(self, gesture):
        wx.CallAfter(self.open)

    def open(self, event=None):
        if not self.dialog:
            gui.mainFrame.prePopup()
            try:
                self.dialog = LookupDialog(gui.mainFrame, api.copyToClip, ui.message)
                self.dialog.Show()
            finally:
                gui.mainFrame.postPopup()
        self.dialog.Raise()
        self.dialog.query.SetFocus()
        self.dialog.query.SelectAll()

    def terminate(self):
        if self.manager:
            self.manager.close()
        if self.dialog:
            self.dialog.Destroy()
        self.menu.Unbind(wx.EVT_MENU, handler=self.open, source=self.item)
        self.tools.DestroyItem(self.head)
        super().terminate()
