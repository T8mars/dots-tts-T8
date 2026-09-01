const { app, BrowserWindow, dialog, ipcMain, shell } = require("electron");
const fs = require("node:fs");
const net = require("node:net");
const path = require("node:path");
const { spawn } = require("node:child_process");
const { JsonLineParser } = require("./download-events");
const { validateFileHashes } = require("./model-validation");
const { checkForUpdate, downloadUpdate } = require("./updater");

let mainWindow = null;
let pythonProcess = null;
let downloadProcess = null;
let asrProcess = null;
let activePort = null;
let quitting = false;
let pendingUpdate = null;
let downloadedUpdatePath = "";

const state = {
  phase: "starting",
  message: "正在检查运行环境…",
  modelKey: "soar",
  modelDir: "",
  modelValid: false,
  modelIssues: [],
  serviceUrl: "",
  updateStatus: "idle",
  updateVersion: "",
  updateMessage: "尚未检查更新。",
  updateProgress: 0,
  updateReady: false,
  hardware: null,
  asrSidecar: "starting",
  logs: []
};

function projectRoot() {
  return path.resolve(__dirname, "..", "..");
}

function resourcesRoot() {
  return app.isPackaged ? process.resourcesPath : projectRoot();
}

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

function catalog() {
  return readJson(path.join(resourcesRoot(), "manifests", "dots_tts_models.json"));
}

function baseline() {
  return readJson(path.join(resourcesRoot(), "T8_UPSTREAM_BASELINE.json"));
}

function settingsPath() {
  return path.join(app.getPath("userData"), "settings.json");
}

function outputsDirectory() {
  return path.join(app.getPath("userData"), "outputs");
}

function logsDirectory() {
  return path.join(app.getPath("userData"), "logs");
}

function isolatedPythonEnvironment(extra = {}) {
  const env = { ...process.env };
  for (const key of Object.keys(env)) {
    if (key.toUpperCase().startsWith("PYTHON")) delete env[key];
  }
  return {
    ...env,
    PYTHONUTF8: "1",
    PYTHONNOUSERSITE: "1",
    PYTHONDONTWRITEBYTECODE: "1",
    ...extra
  };
}

function readSettings() {
  try {
    return readJson(settingsPath());
  } catch {
    return {};
  }
}

function writeSettings(patch) {
  const next = { ...readSettings(), ...patch };
  fs.mkdirSync(path.dirname(settingsPath()), { recursive: true });
  fs.writeFileSync(settingsPath(), JSON.stringify(next, null, 2), "utf8");
  return next;
}

function modelArtifact(modelKey) {
  const artifact = catalog().models[modelKey];
  if (!artifact) throw new Error(`Unknown model key: ${modelKey}`);
  return artifact;
}

function validateModelDirectory(modelKey, modelDir) {
  const issues = [];
  if (!modelDir || !fs.existsSync(modelDir)) {
    return { valid: false, issues: [{ file: ".", reason: "模型目录不存在" }] };
  }
  const artifact = modelArtifact(modelKey);
  for (const [relative, metadata] of Object.entries(artifact.files)) {
    const local = path.join(modelDir, ...relative.split("/"));
    if (!fs.existsSync(local)) {
      issues.push({ file: relative, reason: "缺少文件" });
      continue;
    }
    const actual = fs.statSync(local).size;
    if (actual !== Number(metadata.size)) {
      issues.push({
        file: relative,
        reason: "文件大小不匹配",
        expected: Number(metadata.size),
        actual
      });
    }
  }
  return { valid: issues.length === 0, issues };
}

function updateState(patch) {
  Object.assign(state, patch);
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("desktop:state", { ...state });
  }
}

function appendLog(raw) {
  const line = String(raw).trimEnd();
  if (!line) return;
  state.logs.push(line);
  if (state.logs.length > 500) state.logs.splice(0, state.logs.length - 500);
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("desktop:log", line);
  }
}

function runPythonJson(scriptName, args = []) {
  const runtime = runtimePaths();
  const direct = path.join(runtime.appRoot, scriptName);
  const script = fs.existsSync(direct)
    ? direct
    : path.join(runtime.appRoot, "scripts", scriptName);
  const pythonPath = [runtime.sourceRoot, runtime.sitePackages].join(path.delimiter);
  return new Promise((resolve, reject) => {
    const child = spawn(runtime.pythonExe, [script, ...args], {
      cwd: runtime.appRoot,
      windowsHide: true,
      env: isolatedPythonEnvironment({ PYTHONPATH: pythonPath })
    });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => { stdout += chunk.toString("utf8"); });
    child.stderr.on("data", (chunk) => { stderr += chunk.toString("utf8"); });
    child.on("error", reject);
    child.on("exit", (code) => {
      if (code !== 0) {
        reject(new Error(stderr.trim() || `${scriptName} 执行失败（${code}）。`));
        return;
      }
      try {
        resolve(JSON.parse(stdout));
      } catch (error) {
        reject(new Error(`${scriptName} 返回了无效 JSON：${error.message}`));
      }
    });
  });
}

async function inspectHardware() {
  try {
    const hardware = await runPythonJson("t8_environment_report.py");
    updateState({ hardware });
    return hardware;
  } catch (error) {
    appendLog(`Hardware probe failed: ${error.message}`);
    return null;
  }
}

async function exportDiagnosticBundle() {
  const selected = await dialog.showSaveDialog(mainWindow, {
    title: "导出 T8 诊断包",
    defaultPath: path.join(
      app.getPath("downloads"),
      `T8-dots-tts-diagnostics-v${app.getVersion()}.zip`
    ),
    filters: [{ name: "ZIP 诊断包", extensions: ["zip"] }]
  });
  if (selected.canceled || !selected.filePath) return { canceled: true };
  const logFile = path.join(logsDirectory(), "dots-tts.log");
  const result = await runPythonJson("t8_diagnostic_bundle.py", [
    "--output", selected.filePath,
    "--version", app.getVersion(),
    "--log", logFile
  ]);
  appendLog(`Diagnostic bundle exported: ${result.path}`);
  return result;
}

function runtimePaths() {
  if (!app.isPackaged) {
    return {
      pythonExe: path.join(projectRoot(), ".runtime-venv", "Scripts", "python.exe"),
      sourceRoot: path.join(projectRoot(), "src"),
      appRoot: projectRoot(),
      sitePackages: path.join(projectRoot(), ".runtime-venv", "Lib", "site-packages")
    };
  }
  const pythonFolder = fs.readdirSync(process.resourcesPath).find((name) =>
    fs.existsSync(path.join(process.resourcesPath, name, "python.exe"))
  );
  if (!pythonFolder) throw new Error("便携包内未找到 Python 运行时。");
  return {
    pythonExe: path.join(process.resourcesPath, pythonFolder, "python.exe"),
    sourceRoot: path.join(process.resourcesPath, "src"),
    appRoot: process.resourcesPath,
    sitePackages: path.join(process.resourcesPath, "site-packages")
  };
}

function findAvailablePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const address = server.address();
      server.close(() => resolve(address.port));
    });
  });
}

function waitForService(url, processRef) {
  return new Promise((resolve, reject) => {
    const deadline = Date.now() + 10 * 60 * 1000;
    const poll = async () => {
      if (pythonProcess !== processRef || processRef.exitCode !== null) {
        reject(new Error("推理后端在就绪前退出。"));
        return;
      }
      try {
        const response = await fetch(url, { signal: AbortSignal.timeout(2000) });
        if (response.ok) {
          resolve();
          return;
        }
      } catch {}
      if (Date.now() >= deadline) {
        reject(new Error("等待推理后端超时。"));
        return;
      }
      setTimeout(poll, 1000);
    };
    poll();
  });
}

function stopService() {
  if (!pythonProcess || pythonProcess.exitCode !== null) {
    pythonProcess = null;
    return;
  }
  const processRef = pythonProcess;
  pythonProcess = null;
  processRef.kill();
}

function asrDiscoveryPath() {
  return path.join(app.getPath("temp"), "dots-tts-T8", "asr-sidecar.json");
}

function stopAsrSidecar() {
  if (asrProcess && asrProcess.exitCode === null) asrProcess.kill();
  asrProcess = null;
}

async function startAsrSidecar() {
  if (asrProcess && asrProcess.exitCode === null) return true;
  const runtime = runtimePaths();
  const direct = path.join(runtime.appRoot, "t8_asr_sidecar.py");
  const script = fs.existsSync(direct)
    ? direct
    : path.join(runtime.appRoot, "scripts", "t8_asr_sidecar.py");
  const discovery = asrDiscoveryPath();
  fs.mkdirSync(path.dirname(discovery), { recursive: true });
  try { fs.unlinkSync(discovery); } catch {}
  const pythonPath = [runtime.sourceRoot, runtime.sitePackages].join(path.delimiter);
  asrProcess = spawn(
    runtime.pythonExe,
    [script, "--host", "127.0.0.1", "--port", "0", "--discovery", discovery],
    {
      cwd: runtime.appRoot,
      windowsHide: true,
      env: isolatedPythonEnvironment({
        PYTHONPATH: pythonPath,
        HF_HOME: path.join(app.getPath("userData"), "hf-cache")
      })
    }
  );
  const processRef = asrProcess;
  processRef.stdout.on("data", (chunk) => appendLog(`[ASR] ${chunk.toString("utf8")}`));
  processRef.stderr.on("data", (chunk) => appendLog(`[ASR] ${chunk.toString("utf8")}`));
  processRef.on("exit", (code) => {
    if (asrProcess === processRef) asrProcess = null;
    if (!quitting) updateState({ asrSidecar: `stopped (${code})` });
  });
  const deadline = Date.now() + 30_000;
  while (Date.now() < deadline) {
    if (processRef.exitCode !== null) break;
    if (fs.existsSync(discovery)) {
      updateState({ asrSidecar: "ready" });
      appendLog(`ASR sidecar ready: ${discovery}`);
      return true;
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  updateState({ asrSidecar: "error" });
  return false;
}

async function startService() {
  if (pythonProcess && pythonProcess.exitCode === null) return state.serviceUrl;
  const validation = validateModelDirectory(state.modelKey, state.modelDir);
  if (validation.valid) {
    updateState({
      phase: "verifying",
      message: "正在执行完整 SHA-256 校验…",
      modelValid: false,
      modelIssues: []
    });
    try {
      validation.issues.push(
        ...(await validateFileHashes(
          modelArtifact(state.modelKey).files,
          state.modelDir,
          (relative) => updateState({ message: `正在校验 ${relative}…` })
        ))
      );
    } catch (error) {
      validation.issues.push({
        file: ".",
        reason: `SHA-256 校验失败：${error.message}`
      });
    }
    validation.valid = validation.issues.length === 0;
  }
  if (!validation.valid) {
    updateState({
      phase: "model-required",
      message: "请选择或下载完整模型。",
      modelValid: false,
      modelIssues: validation.issues
    });
    throw new Error("模型校验失败。");
  }

  const runtime = runtimePaths();
  for (const required of [runtime.pythonExe, runtime.sourceRoot, runtime.sitePackages]) {
    if (!fs.existsSync(required)) throw new Error(`运行时文件缺失：${required}`);
  }
  fs.mkdirSync(outputsDirectory(), { recursive: true });
  fs.mkdirSync(logsDirectory(), { recursive: true });
  activePort = await findAvailablePort();
  const url = `http://127.0.0.1:${activePort}`;
  const logFile = path.join(logsDirectory(), "dots-tts.log");
  const pythonPath = [runtime.sourceRoot, runtime.appRoot, runtime.sitePackages]
    .join(path.delimiter);

  const artifact = modelArtifact(state.modelKey);
  const isEdit = artifact.runtime === "edit";
  updateState({
    phase: "starting-service",
    message: isEdit
      ? "正在载入 dots.tts.edit，首次启动可能需要几分钟…"
      : "正在载入 dots.tts 模型，首次启动可能需要几分钟…",
    modelValid: true,
    modelIssues: []
  });
  appendLog(`Starting backend: ${runtime.pythonExe}`);
  appendLog(`Model: ${state.modelDir}`);
  appendLog(`Upstream: ${baseline().tag} ${baseline().commit}`);

  const backendArgs = isEdit
    ? [
        path.join(runtime.appRoot, "apps", "edit_playground", "app.py"),
        "--model-name-or-path", state.modelDir,
        "--host", "127.0.0.1",
        "--port", String(activePort),
        "--output-dir", path.join(outputsDirectory(), "edit"),
        "--history-root", path.join(app.getPath("userData"), "edit-history"),
        "--precision", "bfloat16",
        "--no-optimize",
        "--skip-warmup"
      ]
    : [
        path.join(runtime.appRoot, "apps", "gradio", "app.py"),
        "--model-name-or-path", state.modelDir,
        "--host", "127.0.0.1",
        "--port", String(activePort),
        "--output-dir", outputsDirectory(),
        "--log-file", logFile,
        "--execution-mode", "generate_stream",
        "--precision", "bfloat16",
        "--skip-warmup"
      ];
  pythonProcess = spawn(runtime.pythonExe, backendArgs, {
    cwd: runtime.appRoot,
    windowsHide: true,
    env: isolatedPythonEnvironment({
      PYTHONPATH: pythonPath,
      HF_HOME: path.join(app.getPath("userData"), "hf-cache")
    })
  });
  const processRef = pythonProcess;
  processRef.stdout.on("data", (chunk) => appendLog(chunk.toString("utf8")));
  processRef.stderr.on("data", (chunk) => appendLog(chunk.toString("utf8")));
  processRef.on("exit", (code) => {
    appendLog(`Backend exited with code ${code}`);
    if (pythonProcess === processRef) pythonProcess = null;
    if (!quitting) {
      updateState({ phase: "error", message: `推理后端已退出（${code}）。` });
    }
  });

  await waitForService(url, processRef);
  updateState({ phase: "ready", message: "模型已就绪。", serviceUrl: url });
  await mainWindow.loadURL(url);
  return url;
}

async function chooseModelDirectory() {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "选择完整的 dots.tts 模型目录",
    properties: ["openDirectory"]
  });
  if (result.canceled || !result.filePaths[0]) return { ...state };
  const modelDir = result.filePaths[0];
  const validation = validateModelDirectory(state.modelKey, modelDir);
  if (validation.valid) {
    updateState({
      phase: "verifying",
      message: "正在执行完整 SHA-256 校验…",
      modelDir,
      modelValid: false,
      modelIssues: []
    });
    try {
      validation.issues.push(
        ...(await validateFileHashes(
          modelArtifact(state.modelKey).files,
          modelDir,
          (relative) => updateState({ message: `正在校验 ${relative}…` })
        ))
      );
    } catch (error) {
      validation.issues.push(`SHA-256 校验失败：${error.message}`);
    }
    validation.valid = validation.issues.length === 0;
  }
  writeSettings({ modelKey: state.modelKey, modelDir });
  updateState({
    modelDir,
    modelValid: validation.valid,
    modelIssues: validation.issues,
    phase: validation.valid ? "idle" : "model-required",
    message: validation.valid ? "模型尺寸与 SHA-256 校验通过，可以启动。" : "模型校验失败。"
  });
  return { ...state };
}

async function chooseDownloadRoot() {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "选择模型下载目录",
    defaultPath: path.join(app.getPath("userData"), "models"),
    properties: ["openDirectory", "createDirectory"]
  });
  return result.canceled ? "" : result.filePaths[0];
}

async function downloadModel(modelKey) {
  if (downloadProcess && downloadProcess.exitCode === null) {
    throw new Error("已有模型下载任务正在运行。");
  }
  const targetRoot = await chooseDownloadRoot();
  if (!targetRoot) return { ...state };
  const runtime = runtimePaths();
  const script = path.join(runtime.appRoot, "t8_download_model.py");
  const actualScript = fs.existsSync(script)
    ? script
    : path.join(runtime.appRoot, "scripts", "t8_download_model.py");
  const pythonPath = [runtime.sourceRoot, runtime.sitePackages].join(path.delimiter);
  updateState({ phase: "downloading", message: "正在下载并校验模型…", modelKey });
  appendLog(`Downloading ${modelKey} to ${targetRoot}`);

  downloadProcess = spawn(runtime.pythonExe, [
    actualScript,
    "--model", modelKey,
    "--target-root", targetRoot,
    "--cache-dir", path.join(app.getPath("userData"), "hf-cache")
  ], {
    cwd: runtime.appRoot,
    windowsHide: true,
    env: isolatedPythonEnvironment({ PYTHONPATH: pythonPath })
  });
  const processRef = downloadProcess;
  const eventParser = new JsonLineParser();
  const handleDownloadEvent = (payload) => {
    if (payload.event === "retry") {
      updateState({
        phase: "downloading",
        message: `网络重试 ${payload.attempt}/${payload.max_attempts}…`
      });
    }
    if (payload.event === "ready") {
      const validation = validateModelDirectory(modelKey, payload.path);
      writeSettings({ modelKey, modelDir: payload.path });
      updateState({
        modelKey,
        modelDir: payload.path,
        modelValid: validation.valid,
        modelIssues: validation.issues,
        phase: validation.valid ? "idle" : "error",
        message: validation.valid ? "模型下载与校验完成。" : "下载模型校验失败。"
      });
    }
  };
  processRef.stdout.on("data", (chunk) => {
    const text = chunk.toString("utf8");
    appendLog(text);
    for (const payload of eventParser.push(text)) handleDownloadEvent(payload);
  });
  processRef.stderr.on("data", (chunk) => appendLog(chunk.toString("utf8")));
  processRef.on("exit", (code) => {
    for (const payload of eventParser.flush()) handleDownloadEvent(payload);
    if (downloadProcess === processRef) downloadProcess = null;
    if (code && state.phase === "downloading") {
      updateState({ phase: "error", message: `模型下载失败（${code}）。` });
    }
  });
  return { ...state };
}

function cancelDownload() {
  if (downloadProcess && downloadProcess.exitCode === null) {
    downloadProcess.kill();
    downloadProcess = null;
    updateState({ phase: "model-required", message: "模型下载已取消，可稍后继续。" });
    return true;
  }
  return false;
}

async function checkDesktopUpdate() {
  if (!app.isPackaged) {
    updateState({
      updateStatus: "development",
      updateMessage: "开发模式不执行在线更新。",
      updateReady: false
    });
    return { available: false, reason: "development" };
  }
  updateState({
    updateStatus: "checking",
    updateMessage: "正在检查桌面更新…",
    updateProgress: 0,
    updateReady: false
  });
  try {
    const result = await checkForUpdate({ currentVersion: app.getVersion() });
    pendingUpdate = result.available ? result : null;
    downloadedUpdatePath = "";
    updateState({
      updateStatus: result.available ? "available" : "current",
      updateVersion: result.version || "",
      updateMessage: result.available
        ? `发现 v${result.version}，可下载校验后安装。`
        : "当前已经是最新稳定版。",
      updateProgress: 0,
      updateReady: false
    });
    return result;
  } catch (error) {
    pendingUpdate = null;
    updateState({
      updateStatus: "error",
      updateMessage: `检查更新失败：${error.message}`,
      updateReady: false
    });
    return { available: false, reason: "error", error: error.message };
  }
}

async function downloadDesktopUpdate() {
  if (!pendingUpdate?.available) throw new Error("没有可下载的桌面更新。");
  const assetName = path.basename(pendingUpdate.asset.name);
  if (assetName !== pendingUpdate.asset.name) throw new Error("更新文件名无效。");
  const destination = path.join(app.getPath("userData"), "updates", assetName);
  updateState({
    updateStatus: "downloading-update",
    updateMessage: `正在下载 v${pendingUpdate.version}…`,
    updateProgress: 0,
    updateReady: false
  });
  try {
    downloadedUpdatePath = await downloadUpdate(
      pendingUpdate,
      destination,
      ({ received, total }) => {
        const progress = total ? Math.min(100, Math.round((received / total) * 100)) : 0;
        updateState({
          updateStatus: "downloading-update",
          updateMessage: `正在下载并校验 v${pendingUpdate.version}：${progress}%`,
          updateProgress: progress
        });
      }
    );
    updateState({
      updateStatus: "ready-to-update",
      updateMessage: `v${pendingUpdate.version} 已通过 SHA-256 校验，可安装。`,
      updateProgress: 100,
      updateReady: true
    });
    return { path: downloadedUpdatePath, version: pendingUpdate.version };
  } catch (error) {
    downloadedUpdatePath = "";
    updateState({
      updateStatus: "error",
      updateMessage: `更新下载失败：${error.message}`,
      updateReady: false
    });
    throw error;
  }
}

function applyDesktopUpdate() {
  if (!app.isPackaged) throw new Error("开发模式不能替换应用文件。");
  if (!pendingUpdate?.available || !downloadedUpdatePath) {
    throw new Error("更新尚未下载并校验完成。");
  }
  const runtime = runtimePaths();
  const updaterScript = path.join(process.resourcesPath, "t8_apply_update.py");
  if (!fs.existsSync(updaterScript)) throw new Error("便携包内缺少更新执行器。");
  const applicationRoot = path.dirname(process.execPath);
  const helper = spawn(
    runtime.pythonExe,
    [
      updaterScript,
      "--archive",
      downloadedUpdatePath,
      "--expected-sha256",
      pendingUpdate.asset.sha256,
      "--app-root",
      applicationRoot,
      "--current-version",
      app.getVersion(),
      "--wait-pid",
      String(process.pid),
      "--relaunch",
      process.execPath
    ],
    {
      cwd: app.getPath("userData"),
      detached: true,
      windowsHide: true,
      stdio: "ignore",
      env: isolatedPythonEnvironment()
    }
  );
  helper.unref();
  updateState({ updateStatus: "installing", updateMessage: "应用退出后将自动更新并重启。" });
  setTimeout(() => app.quit(), 250);
  return true;
}

function trustedSender(event) {
  const url = event.senderFrame?.url || "";
  return url.startsWith("file:") || url.startsWith("http://127.0.0.1:");
}

function registerIpc() {
  const guard = (handler) => async (event, ...args) => {
    if (!trustedSender(event)) throw new Error("Untrusted IPC sender.");
    return handler(...args);
  };
  ipcMain.handle("desktop:get-state", guard(() => ({ ...state })));
  ipcMain.handle("desktop:set-model-key", guard((modelKey) => {
    modelArtifact(modelKey);
    const validation = validateModelDirectory(modelKey, state.modelDir);
    writeSettings({ modelKey });
    updateState({ modelKey, modelValid: validation.valid, modelIssues: validation.issues });
    return { ...state };
  }));
  ipcMain.handle("desktop:choose-model-directory", guard(chooseModelDirectory));
  ipcMain.handle("desktop:download-model", guard(downloadModel));
  ipcMain.handle("desktop:cancel-download", guard(cancelDownload));
  ipcMain.handle("desktop:start-service", guard(startService));
  ipcMain.handle("desktop:open-logs", guard(() => shell.openPath(logsDirectory())));
  ipcMain.handle("desktop:open-outputs", guard(() => shell.openPath(outputsDirectory())));
  ipcMain.handle("desktop:export-diagnostics", guard(exportDiagnosticBundle));
  ipcMain.handle("desktop:check-update", guard(checkDesktopUpdate));
  ipcMain.handle("desktop:download-update", guard(downloadDesktopUpdate));
  ipcMain.handle("desktop:apply-update", guard(applyDesktopUpdate));
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1320,
    height: 880,
    minWidth: 980,
    minHeight: 680,
    backgroundColor: "#0c0d12",
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });
  mainWindow.removeMenu();
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("https://github.com/") || url.startsWith("https://huggingface.co/")) {
      shell.openExternal(url);
    }
    return { action: "deny" };
  });
  mainWindow.webContents.on("will-navigate", (event, url) => {
    const localService = activePort && url.startsWith(`http://127.0.0.1:${activePort}`);
    if (!url.startsWith("file:") && !localService) event.preventDefault();
  });
  mainWindow.once("ready-to-show", () => mainWindow.show());
  mainWindow.loadFile(path.join(__dirname, "setup.html"));
}

const singleInstance = app.requestSingleInstanceLock();
if (!singleInstance) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
  app.whenReady().then(() => {
    fs.mkdirSync(outputsDirectory(), { recursive: true });
    fs.mkdirSync(logsDirectory(), { recursive: true });
    const settings = readSettings();
    const requestedModelKey = settings.modelKey || "soar";
    const modelKey = catalog().models[requestedModelKey] ? requestedModelKey : "soar";
    const modelDir = settings.modelDir || "";
    const validation = validateModelDirectory(modelKey, modelDir);
    Object.assign(state, {
      phase: validation.valid ? "idle" : "model-required",
      message: validation.valid ? "模型已配置，可以启动。" : "请选择或下载 dots.tts 模型。",
      modelKey,
      modelDir,
      modelValid: validation.valid,
      modelIssues: validation.issues
    });
    registerIpc();
    createWindow();
    setTimeout(() => startAsrSidecar(), 500);
    setTimeout(() => inspectHardware(), 250);
    setTimeout(() => checkDesktopUpdate(), 1500);
  });
}

app.on("before-quit", () => {
  quitting = true;
  cancelDownload();
  stopService();
  stopAsrSidecar();
});
app.on("window-all-closed", () => app.quit());
