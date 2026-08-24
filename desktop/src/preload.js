const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("dotsDesktop", {
  getState: () => ipcRenderer.invoke("desktop:get-state"),
  setModelKey: (key) => ipcRenderer.invoke("desktop:set-model-key", key),
  chooseModelDirectory: () => ipcRenderer.invoke("desktop:choose-model-directory"),
  downloadModel: (key) => ipcRenderer.invoke("desktop:download-model", key),
  cancelDownload: () => ipcRenderer.invoke("desktop:cancel-download"),
  startService: () => ipcRenderer.invoke("desktop:start-service"),
  openLogs: () => ipcRenderer.invoke("desktop:open-logs"),
  openOutputs: () => ipcRenderer.invoke("desktop:open-outputs"),
  exportDiagnostics: () => ipcRenderer.invoke("desktop:export-diagnostics"),
  checkUpdate: () => ipcRenderer.invoke("desktop:check-update"),
  downloadUpdate: () => ipcRenderer.invoke("desktop:download-update"),
  applyUpdate: () => ipcRenderer.invoke("desktop:apply-update"),
  onState: (callback) => ipcRenderer.on("desktop:state", (_event, state) => callback(state)),
  onLog: (callback) => ipcRenderer.on("desktop:log", (_event, line) => callback(line))
});
