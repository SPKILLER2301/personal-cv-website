let fitToScreen = true;

function applyAutoFit() {
  const wrapper = document.getElementById("cvScaleWrapper");
  const sheet = document.getElementById("cvSheet");
  sheet.style.transform = "";
  wrapper.style.height = "";

  if (!fitToScreen || window.innerWidth < 768) return;

  const availableHeight = window.innerHeight - 76;
  const sheetHeight = sheet.scrollHeight;
  if (sheetHeight > availableHeight && availableHeight > 300) {
    const scale = Math.max(0.65, availableHeight / sheetHeight);
    sheet.style.transform = `scale(${scale.toFixed(4)})`;
    wrapper.style.height = `${Math.ceil(sheetHeight * scale)}px`;
  }
}

document.getElementById("fitToggleBtn").addEventListener("click", () => {
  fitToScreen = !fitToScreen;
  document.getElementById("fitToggleLabel").textContent = fitToScreen
    ? "Đang căn vừa màn hình"
    : "Kích thước gốc 100%";
  applyAutoFit();
});

window.addEventListener("resize", applyAutoFit);

document.getElementById("printBtn").addEventListener("click", () => {
  window.print();
});

let toastTimer;
function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.add("hidden"), 2500);
}

document.getElementById("copyEmailBtn").addEventListener("click", () => {
  const email = document.getElementById("cvEmail").textContent;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(email).then(() => showToast("Đã sao chép: " + email)).catch(() => fallbackCopy(email));
  } else {
    fallbackCopy(email);
  }
});

function fallbackCopy(text) {
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  try {
    document.execCommand("copy");
    showToast("Đã sao chép: " + text);
  } catch (e) {
    showToast("Không thể sao chép tự động");
  }
  document.body.removeChild(ta);
}

requestAnimationFrame(applyAutoFit);
document.fonts.ready.then(applyAutoFit);
