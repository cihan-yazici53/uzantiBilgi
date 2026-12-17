import wx
from .lookup import search

from .strings import language, messages
from languageHandler import getLanguage

LANG = language(getLanguage())
UI = messages(LANG)
TITLE = UI["title"]

class LookupDialog(wx.Dialog):
    def __init__(self, parent, copy_text, announce):
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.copy_text, self.announce = copy_text, announce
        box = wx.BoxSizer(wx.VERTICAL)
        def add(control, weight=0):
            box.Add(control, weight, wx.ALL | wx.EXPAND, self.FromDIP(6))
            return control
        add(wx.StaticText(self, label=UI["query"]))
        self.query = add(wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER, name=UI["query"].replace("&", "")))
        self.query.SetMaxLength(1024)
        button = add(wx.Button(self, label=UI["find"]))
        add(wx.StaticText(self, label=UI["result"]))
        self.result = add(wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY, name=UI["result"].replace("&", "")), 1)
        self.copy_button = add(wx.Button(self, label=UI["copy"]))
        self.copy_button.Disable()
        help_button = add(wx.Button(self, label=UI["help"]))
        close = add(wx.Button(self, label=UI["close"]))
        self.SetSizer(box)
        self.SetMinSize(self.FromDIP((360, 345)))
        self.SetSize(self.FromDIP((600, 460)))
        self.CentreOnScreen()
        button.Bind(wx.EVT_BUTTON, self.run)
        self.query.Bind(wx.EVT_TEXT_ENTER, self.run)
        self.copy_button.Bind(wx.EVT_BUTTON, self.copy)
        help_button.Bind(wx.EVT_BUTTON, self.help)
        close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        self.Bind(wx.EVT_CHAR_HOOK, self.key)
        self.Bind(wx.EVT_CLOSE, lambda e: self.Destroy())
        self.query.SetFocus()

    def run(self, event=None):
        text = search(self.query.Value, LANG)
        self.result.ChangeValue(text)
        self.result.SetInsertionPoint(0)
        self.copy_button.Enable()
        self.result.SetFocus()
        wx.CallAfter(self.announce, text)

    def copy(self, event=None):
        if not self.result.Value:
            self.announce(UI["first"])
            return
        success = self.copy_text(self.result.Value)
        self.announce(UI["copied"] if success else UI["error"])

    def help(self, event=None):
        previous = wx.Window.FindFocus()
        wx.MessageBox(UI["helpText"], UI["helpTitle"], wx.OK, self)
        if previous:
            previous.SetFocus()

    def key(self, e):
        k = e.KeyCode
        if k == wx.WXK_ESCAPE:
            if self.query.Value or self.result.Value:
                self.query.Clear()
                self.result.Clear()
                self.copy_button.Disable()
                self.query.SetFocus()
            else:
                self.Close()
        elif k == wx.WXK_F6:
            (self.query if self.result.HasFocus() else self.result).SetFocus()
        elif k == wx.WXK_F1:
            self.help()
        elif e.ControlDown() and e.ShiftDown() and k == ord("C"):
            self.copy()
        elif e.AltDown() and not e.ControlDown():
            actions = {"query": self.query.SetFocus, "find": self.run,
                       "result": self.result.SetFocus, "copy": self.copy}
            for label, action in actions.items():
                if "&" in UI[label] and k == ord(UI[label].split("&")[1][0].upper()):
                    action()
                    return
            e.Skip()
        else:
            e.Skip()
