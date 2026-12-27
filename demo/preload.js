const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('api', {
  ping: (text) => ipcRenderer.invoke('ping', text),
  note: (text) => ipcRenderer.send('note', text),
})
