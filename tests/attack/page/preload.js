const { contextBridge, ipcRenderer } = require('electron')

// Far more than a real preload should expose: the test wants to try every channel.
contextBridge.exposeInMainWorld('api', {
  send: (channel, ...args) => ipcRenderer.send(channel, ...args),
  invoke: (channel, ...args) => ipcRenderer.invoke(channel, ...args),
})
