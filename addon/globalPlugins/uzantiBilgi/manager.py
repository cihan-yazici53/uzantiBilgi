"""NVDA menu for the catalog. Network operations never run on the GUI thread."""
import datetime
import json
from pathlib import Path
from threading import Thread
import time
import webbrowser

import globalVars
import gui
import ui
import wx

from . import updates
from .dialog import LANG, TITLE
from .lookup import catalog, use_catalog


class Manager:
    def __init__(self, menu):
        self.menu = menu
        self.live = True
        self.busy = False
        self.timer = None
        self.labels = json.loads(Path(__file__).with_name("updates-ui.json").read_text("utf8"))[LANG]
        self.labels["local"] = self.labels["suggest"] + " (.txt)…"
        self.labels["suggest"] += " (GitHub)…"
        self.menu.AppendSeparator()
        self.actions = {}
        for key, fn in (("info",self.info),("import",self.pick),("rollback",self.rollback),
                        ("check",self.check),("weekly",self.weekly),("suggest",self.suggest),("local",self.local)):
            if key in ("check", "suggest"):
                self.menu.AppendSeparator()
            kind = wx.ITEM_CHECK if key == "weekly" else wx.ITEM_NORMAL
            item = self.menu.Append(wx.ID_ANY,self.labels[key],kind=kind)
            self.menu.Bind(wx.EVT_MENU,fn,item)
            self.actions[key] = item
        self.store = None
        self.refresh()
        self.worker(self.start)

    def start(self):
        self.store = updates.Store(Path(globalVars.appArgs.configPath)/"uzantiBilgiCatalog",LANG)
        return "recovered" if self.store.recovered else None

    def refresh(self):
        s = self.store
        ready = bool(s and not self.busy)
        for k,item in self.actions.items():
            enabled = ready
            if k in ("weekly","check"):
                enabled = ready and updates.ONLINE
            if k=="rollback":
                enabled = ready and bool(s.state["previous"])
            item.Enable(enabled)
        self.actions["weekly"].Check(bool(s and updates.ONLINE and s.state["weekly"]))

    def worker(self, operation, automatic=False):
        if self.busy:
            ui.message(self.labels["busy"])
            return
        self.busy=True
        self.refresh()
        def run():
            try:
                result=operation()
            except OSError:
                result="failed" if automatic or (self.store and operation==self.store.check) else "saveError"
            except Exception:
                result="invalid"
            if self.live:
                wx.CallAfter(self.finish,result,automatic)
        Thread(target=run,name="uzantiBilgiCatalog",daemon=True).start()

    def finish(self,result,automatic=False):
        if not self.live:
            return
        self.busy=False
        if self.store:
            use_catalog(LANG,self.store.data)
        self.refresh()
        if result and not (automatic and result in ("same","failed","older")):
            ui.message(self.labels[result])
        if self.store and updates.ONLINE and self.store.state["weekly"]:
            if self.timer:
                self.timer.Stop()
            delay=15000 if result is None and self.store.due(time.time()) else 3600000
            self.timer=wx.CallLater(delay,self.tick)

    def tick(self):
        if not self.live or not self.store.state['weekly'] or not updates.ONLINE:
            return
        if not self.busy and self.store.due(time.time()):
            self.worker(self.store.check,True)
        else:
            self.timer=wx.CallLater(3600000,self.tick)

    def check(self,event):
        if not updates.ONLINE:
            ui.message(self.labels["offline"])
            return
        ui.message(self.labels["checking"])
        self.worker(self.store.check)

    def weekly(self,event):
        enable=event.IsChecked()
        if not updates.ONLINE or (enable and not self.confirm("privacy")):
            self.refresh()
            return
        self.worker(lambda:self.store.save(weekly=enable))

    def confirm(self,key):
        # Only an explicit Yes authorizes network access or rollback.
        gui.mainFrame.prePopup()
        try:
            style = wx.YES_NO | wx.NO_DEFAULT | wx.CANCEL | wx.ICON_QUESTION
            with wx.MessageDialog(gui.mainFrame, self.labels[key], TITLE, style) as dialog:
                return dialog.ShowModal() == wx.ID_YES
        finally:
            gui.mainFrame.postPopup()

    def info(self,event):
        s=self.store.state
        rows=catalog(LANG)
        last=datetime.datetime.fromtimestamp(s['checked']).strftime("%Y-%m-%d %H:%M") if s['checked'] else self.labels['never']
        lines=[self.labels[k]+": "+str(value) for k,value in (
            ("version",s['current']),("extensions",len(rows)),("entries",sum(map(len,rows.values()))),("last",last))]
        if updates.ONLINE:
            lines.append(self.labels["privacy"])
        else:
            lines.extend([self.labels['offline'],self.labels['manual']])
        gui.messageBox("\n".join(lines),self.labels['info'],wx.OK|wx.ICON_INFORMATION)

    def pick(self,event):
        gui.mainFrame.prePopup()
        try:
            with wx.FileDialog(gui.mainFrame,self.labels["import"],wildcard="*.ubcat|*.ubcat",
                               style=wx.FD_OPEN|wx.FD_FILE_MUST_EXIST) as dlg:
                if dlg.ShowModal()!=wx.ID_OK:
                    return
                path=dlg.GetPath()
        finally:
            gui.mainFrame.postPopup()
        self.worker(lambda:self.store.install(updates.read_local(path)))

    def rollback(self,event):
        if self.confirm("rollback"):
            self.worker(self.store.rollback)

    def suggest(self,event):
        if updates.ONLINE and self.confirm("confirm"):
            webbrowser.open(updates.ISSUES)

    def local(self,event):
        gui.mainFrame.prePopup()
        try:
            with wx.TextEntryDialog(gui.mainFrame,self.labels["extensions"],self.labels["local"]) as dlg:
                if dlg.ShowModal()!=wx.ID_OK:
                    return
                text=dlg.GetValue().strip()[:128]
            if not text:
                return
            with wx.FileDialog(gui.mainFrame,self.labels["local"],defaultFile="uzantiBilgi.txt",
                               wildcard="*.txt|*.txt", style=wx.FD_SAVE|wx.FD_OVERWRITE_PROMPT) as dlg:
                if dlg.ShowModal()==wx.ID_OK:
                    Path(dlg.GetPath()).write_text(text+"\n",encoding="utf8")
        except OSError:
            ui.message(self.labels["saveError"])
        finally:
            gui.mainFrame.postPopup()

    def close(self):
        self.live=False
        if self.timer:
            self.timer.Stop()
        use_catalog(LANG,None)

