// Runs before the page's scripts, as in Electron. It shares the page's JavaScript world, so
// expose narrow functions, never `ipcRenderer` itself or a channel chosen by the caller.
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('vanadium', {
  greet: (name) => ipcRenderer.invoke('greet', String(name)),
  log: (text) => ipcRenderer.send('log', String(text)),
})
