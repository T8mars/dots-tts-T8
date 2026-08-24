const statusText = document.getElementById("status-text");
const statusDot = document.getElementById("status-dot");
const modelPath = document.getElementById("model-path");
const issues = document.getElementById("issues");
const startButton = document.getElementById("start");
const downloadButton = document.getElementById("download-model");
const cancelButton = document.getElementById("cancel-download");
const logs = document.getElementById("logs");
const updateMessage = document.getElementById("update-message");
const updateProgress = document.getElementById("update-progress");
const downloadUpdate = document.getElementById("download-update");
const applyUpdate = document.getElementById("apply-update");
const hardwareSummary = document.getElementById("hardware-summary");
const hardwareAdvice = document.getElementById("hardware-advice");
let currentState = null;

function render(state) {
  currentState = state;
  statusText.textContent = state.message;
  statusDot.className = `status-dot ${state.phase}`;
  modelPath.textContent = state.modelDir || "尚未选择";
  startButton.disabled = !state.modelValid || state.phase === "downloading";
  startButton.textContent = state.modelKey === "edit"
    ? "启动语音编辑工作室"
    : "启动语音工作室";
  cancelButton.classList.toggle("hidden", state.phase !== "downloading");
  downloadButton.disabled = state.phase === "downloading";
  updateMessage.textContent = state.updateMessage || "尚未检查更新。";
  updateProgress.style.width = `${Number(state.updateProgress || 0)}%`;
  downloadUpdate.classList.toggle("hidden", state.updateStatus !== "available");
  applyUpdate.classList.toggle("hidden", !state.updateReady);
  if (state.hardware) {
    const profile = state.hardware.vram_recommendation || {};
    hardwareSummary.textContent = state.hardware.torch_cuda_available
      ? `${state.hardware.gpu_name} · ${profile.total_gib ?? "?"} GiB · ${profile.profile || "unknown"}`
      : "未检测到可用 NVIDIA CUDA";
    hardwareAdvice.textContent = state.hardware.torch_cuda_available
      ? `建议模型：${profile.recommended_model}；分段 Tokens：${profile.max_segment_tokens}；ASR 隔离服务：${state.asrSidecar}`
      : "桌面 BF16 推理需要 NVIDIA CUDA。";
  }
  issues.innerHTML = "";
  for (const issue of state.modelIssues || []) {
    const item = document.createElement("div");
    item.textContent = `${issue.file}：${issue.reason}`;
    issues.appendChild(item);
  }
  for (const card of document.querySelectorAll(".model-card")) {
    card.classList.toggle("selected", card.dataset.model === state.modelKey);
  }
  if (state.logs && !logs.textContent) {
    logs.textContent = state.logs.join("\n");
  }
}

for (const card of document.querySelectorAll(".model-card")) {
  card.addEventListener("click", async () => {
    render(await window.dotsDesktop.setModelKey(card.dataset.model));
  });
}

document.getElementById("choose-model").addEventListener("click", async () => {
  render(await window.dotsDesktop.chooseModelDirectory());
});
downloadButton.addEventListener("click", async () => {
  render(await window.dotsDesktop.downloadModel(currentState.modelKey));
});
cancelButton.addEventListener("click", async () => {
  await window.dotsDesktop.cancelDownload();
});
startButton.addEventListener("click", async () => {
  startButton.disabled = true;
  try {
    await window.dotsDesktop.startService();
  } catch (error) {
    statusText.textContent = error.message;
  }
});
document.getElementById("open-logs").addEventListener("click", () => window.dotsDesktop.openLogs());
document.getElementById("open-outputs").addEventListener("click", () => window.dotsDesktop.openOutputs());
document.getElementById("export-diagnostics").addEventListener("click", async () => {
  try {
    const result = await window.dotsDesktop.exportDiagnostics();
    if (!result.canceled) statusText.textContent = `诊断包已导出：${result.path}`;
  } catch (error) {
    statusText.textContent = `诊断包导出失败：${error.message}`;
  }
});
document.getElementById("check-update").addEventListener("click", () => window.dotsDesktop.checkUpdate());
downloadUpdate.addEventListener("click", () => window.dotsDesktop.downloadUpdate());
applyUpdate.addEventListener("click", () => window.dotsDesktop.applyUpdate());

window.dotsDesktop.onState(render);
window.dotsDesktop.onLog((line) => {
  logs.textContent += `${logs.textContent ? "\n" : ""}${line}`;
  logs.scrollTop = logs.scrollHeight;
});
window.dotsDesktop.getState().then(render);
