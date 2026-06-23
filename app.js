// Load all HTML templates before initializing PyScript
async function initTemplates() {
  try {
    // 1. Tải màn hình Đăng nhập
    const resLogin = await fetch('./templates/login.html');
    document.getElementById('login-screen').innerHTML = await resLogin.text();

    // 2. Tải cấu trúc Dashboard chính (sidebar, stats bar, và reports tab)
    const resDash = await fetch('./templates/dashboard.html');
    document.getElementById('dashboard-container').innerHTML = await resDash.text();

    // 3. Tải và phân tích Tab Đơn hàng & Giỏ hàng
    const resOrder = await fetch('./templates/order.html');
    const orderHtml = await resOrder.text();
    const orderDoc = new DOMParser().parseFromString(orderHtml, 'text/html');
    
    document.getElementById('tab-orders').innerHTML = orderDoc.getElementById('order-content-template').innerHTML;
    document.getElementById('tab-cart').innerHTML = orderDoc.getElementById('cart-content-template').innerHTML;
    
    // Append các modal của order vào body
    document.body.appendChild(orderDoc.getElementById('modal-cancel-refund'));
    document.body.appendChild(orderDoc.getElementById('modal-exchange-product'));

    // 4. Tải và phân tích Tab Sản phẩm & Tồn kho
    const resProduct = await fetch('./templates/product.html');
    const productHtml = await resProduct.text();
    const productDoc = new DOMParser().parseFromString(productHtml, 'text/html');
    
    document.getElementById('tab-products').innerHTML = productDoc.getElementById('product-content-template').innerHTML;
    document.getElementById('tab-inventory').innerHTML = productDoc.getElementById('inventory-content-template').innerHTML;
    
    // Append các modal của product vào body
    document.body.appendChild(productDoc.getElementById('quantity-modal'));
    document.body.appendChild(productDoc.getElementById('barcode-modal'));

    // 5. Tải và phân tích Modal Employee PIN
    const resEmp = await fetch('./templates/employee.html');
    const empHtml = await resEmp.text();
    const empDoc = new DOMParser().parseFromString(empHtml, 'text/html');
    document.body.appendChild(empDoc.getElementById('modal-manage-pin'));

    // 6. Tải và phân tích Tab Báo Cáo
    const resReport = await fetch('./templates/report.html');
    const reportHtml = await resReport.text();
    const reportDoc = new DOMParser().parseFromString(reportHtml, 'text/html');
    document.getElementById('tab-reports').innerHTML = reportDoc.getElementById('reports-content-template').innerHTML;

    // Đánh dấu đã tải xong toàn bộ HTML component templates
    window.templatesLoaded = true;
  } catch (err) {
    console.error("Lỗi khi tải các giao diện thành phần:", err);
  }
}

initTemplates();

function switchDashboardTab(tabName) {
  document
    .querySelectorAll(".dashboard-section")
    .forEach((sec) => sec.classList.remove("active-section"));
  const targetSection = document.getElementById("tab-" + tabName);
  if (targetSection) targetSection.classList.add("active-section");

  document
    .querySelectorAll(".menu-btn")
    .forEach((btn) => btn.classList.remove("active"));
  const activeBtn = document.getElementById("btn-tab-" + tabName);
  if (activeBtn) activeBtn.classList.add("active");
}

let reportFolderHandle = null;

async function chooseReportFolder() {
  if (!window.showDirectoryPicker) {
    throw new Error(
      "Trình duyệt hiện không hỗ trợ tính năng lưu thẳng vào thư mục. Hãy dùng Chrome/Edge mới hoặc chạy trên localhost/HTTPS.",
    );
  }
  reportFolderHandle = await window.showDirectoryPicker({
    mode: "readwrite",
  });
  setExportStatus(`Đã chọn thư mục: ${reportFolderHandle.name}`);
  return reportFolderHandle;
}

async function exportReportToExcel() {
  try {
    setExportStatus("Đang tạo báo cáo Excel...");
    let rows = await window.get_report_export_data();
    if (rows && typeof rows.toJs === "function") {
      rows = rows.toJs();
    }
    if (!Array.isArray(rows)) {
      if (rows && typeof rows.length === "number") {
        rows = Array.from(rows);
      } else {
        rows = [];
      }
    }
    rows = rows.map((row) => {
      if (row && typeof row.toJs === "function") {
        row = row.toJs();
      }
      if (Array.isArray(row)) {
        return row.map((cell) =>
          cell === null || cell === undefined ? "" : cell,
        );
      }
      if (row && typeof row.length === "number") {
        return Array.from(row).map((cell) =>
          cell === null || cell === undefined ? "" : cell,
        );
      }
      return [row === null || row === undefined ? "" : row];
    });
    if (!rows.length || !Array.isArray(rows[0])) {
      throw new Error(
        "Dữ liệu xuất báo cáo không hợp lệ. Vui lòng kiểm tra lại dữ liệu trả về từ Python.",
      );
    }
    const wb = XLSX.utils.book_new();
    const sheet = XLSX.utils.aoa_to_sheet(rows);
    XLSX.utils.book_append_sheet(wb, sheet, "Báo cáo");
    const wbout = XLSX.write(wb, { bookType: "xlsx", type: "array" });
    const blob = new Blob([wbout], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    });
    const filename = `Bao_cao_kinh_te_${new Date().toISOString().slice(0, 10)}.xlsx`;

    if (window.showDirectoryPicker) {
      const dirHandle =
        reportFolderHandle || (await chooseReportFolder());
      const fileHandle = await dirHandle.getFileHandle(filename, {
        create: true,
      });
      const writable = await fileHandle.createWritable();
      await writable.write(blob);
      await writable.close();
      setExportStatus(`Đã lưu file báo cáo: ${filename}`);
      openBlobPreview(blob);
    } else {
      fallbackDownload(blob, filename);
      setExportStatus(
        "Trình duyệt không hỗ trợ lưu thẳng. Đã tạo file để tải xuống.",
      );
    }
  } catch (err) {
    console.error(err);
    setExportStatus(err.message || "Lỗi khi xuất báo cáo.", true);
  }
}

function openBlobPreview(blob) {
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank");
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

function fallbackDownload(blob, filename) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.style.display = "none";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}

function setExportStatus(text, isError = false) {
  const status = document.getElementById("export-report-status");
  if (!status) return;
  status.innerText = text;
  status.style.color = isError ? "#ef4444" : "#064e3b";
}

let currentAction = null;

// Hàm hiện thông báo thường (chỉ nút OK)
function showNotification(message) {
  document.getElementById("modal-message").innerText = message;
  document.getElementById("modal-actions").innerHTML =
    '<button onclick="closeModal()" style="background:#2563eb; color:white; padding:8px 20px; border-radius:6px; cursor:pointer;">OK</button>';
  document.getElementById("custom-modal").style.display = "flex";
}

// Hàm hiện thông báo xác nhận (OK + Hủy)
function showModal(message, callback, showInput = false) {
  document.getElementById("modal-message").innerText = message;

  // Hiện hoặc ẩn ô nhập liệu tùy theo mục đích
  const inputField = document.getElementById("modal-input");
  inputField.style.display = showInput ? "block" : "none";
  inputField.value = ""; // Reset giá trị mỗi khi mở

  currentAction = callback;
  document.getElementById("modal-actions").innerHTML =
    '<button onclick="executeAction()" style="background:#2563eb; color:white; padding:8px 20px; border-radius:6px; margin-right:10px; cursor:pointer;">OK</button>' +
    '<button onclick="closeModal()" style="background:#e2e8f0; padding:8px 20px; border-radius:6px; cursor:pointer;">Huỷ</button>';
  document.getElementById("custom-modal").style.display = "flex";
}

function executeAction() {
  if (currentAction) currentAction(); // Chạy hàm callback từ Python
  closeModal();
}

function closeModal() {
  document.getElementById("custom-modal").style.display = "none";
}

// ==========================================
// TOAST NOTIFICATION SYSTEM (HỆ THỐNG TOAST THÔNG BÁO)
// ==========================================
function showToast(message, type = "warning") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  
  let icon = '<i class="fa-solid fa-triangle-exclamation" style="color: #f59e0b; font-size: 1.25rem;"></i>';
  if (type === "success") {
    icon = '<i class="fa-solid fa-circle-check" style="color: #10b981; font-size: 1.25rem;"></i>';
  } else if (type === "error") {
    icon = '<i class="fa-solid fa-circle-xmark" style="color: #ef4444; font-size: 1.25rem;"></i>';
  }
  
  toast.innerHTML = `
    ${icon}
    <div class="toast-content">${message}</div>
    <button class="toast-close-btn" onclick="this.parentElement.remove()">&times;</button>
  `;
  
  container.appendChild(toast);
  
  // Tự động biến mất sau 4 giây
  setTimeout(() => {
    if (toast && toast.parentElement) {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(100%)";
      setTimeout(() => { if (toast.parentElement) toast.remove(); }, 300);
    }
  }, 4000);
}
window.showToast = showToast;

// ==========================================
// PYSCRIPT LOADED NOTIFICATION
// ==========================================
window.pyScriptLoaded = function() {
  const overlay = document.getElementById("pyscript-loading-overlay");
  if (overlay) {
    overlay.style.opacity = "0";
    setTimeout(() => overlay.remove(), 500);
  }
  showToast("Hệ thống Python đã sẵn sàng!", "success");
};

// ==========================================
// QUÉT MÃ VẠCH (BARCODE SCANNER ENGINE)
// ==========================================
let html5QrcodeScanner = null;

async function openBarcodeScanner() {
  document.getElementById("barcode-modal").classList.add("open");
  const statusEl = document.getElementById("barcode-scanner-status");
  statusEl.innerText = "Đang kết nối camera...";
  
  try {
    if (!html5QrcodeScanner) {
      html5QrcodeScanner = new Html5Qrcode("barcode-reader");
    }
    
    const qrboxConfig = { width: 260, height: 160 }; // Tối ưu hóa vùng quét cho mã vạch
    await html5QrcodeScanner.start(
      { facingMode: "environment" },
      { fps: 15, qrbox: qrboxConfig },
      onScanSuccess,
      onScanError
    );
    statusEl.innerText = "Đang quét... Vui lòng hướng camera về phía mã vạch/QR.";
  } catch (err) {
    console.error(err);
    statusEl.innerText = "Lỗi khởi tạo camera. Vui lòng cấp quyền camera!";
    showToast("Không mở được camera!", "error");
  }
}

async function closeBarcodeScanner() {
  document.getElementById("barcode-modal").classList.remove("open");
  if (html5QrcodeScanner && html5QrcodeScanner.isScanning) {
    try {
      await html5QrcodeScanner.stop();
    } catch (e) {
      console.error("Lỗi đóng camera:", e);
    }
  }
}

function onScanSuccess(decodedText, decodedResult) {
  // Âm thanh bíp báo hiệu quét mã thành công
  playBeepSound();
  closeBarcodeScanner();
  
  showToast(`Đã nhận diện mã: ${decodedText}`, "success");
  
  // Gọi Python xử lý mã vạch
  if (window.handleScannedBarcode) {
    window.handleScannedBarcode(decodedText);
  }
}

function onScanError(err) {
  // Chỉ log debug, không làm phiền trải nghiệm quét
}

function playBeepSound() {
  try {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const oscillator = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioCtx.destination);
    
    oscillator.type = "sine";
    oscillator.frequency.setValueAtTime(950, audioCtx.currentTime);
    gainNode.gain.setValueAtTime(0.1, audioCtx.currentTime);
    
    oscillator.start();
    oscillator.stop(audioCtx.currentTime + 0.12);
  } catch (e) {
    console.warn("Trình duyệt chặn phát âm thanh:", e);
  }
}

window.openBarcodeScanner = openBarcodeScanner;
window.closeBarcodeScanner = closeBarcodeScanner;

// ==========================================
// IN HÓA ĐƠN BÁN LẺ (K80 PRINT ENGINE)
// ==========================================
function printReceipt(orderId) {
  if (!window.getOrderById) {
    showToast("Hệ thống Python chưa sẵn sàng để in!", "error");
    return;
  }
  
  let order = window.getOrderById(orderId);
  if (!order) {
    showToast("Không tìm thấy thông tin đơn hàng!", "error");
    return;
  }
  
  // Chuyển đổi sang JS Object thông thường một cách an toàn nhất
  let plainOrder = {};
  if (typeof order.toJs === "function") {
    plainOrder = order.toJs({ dict_convert: Object.fromEntries });
  } else if (order instanceof Map) {
    plainOrder = Object.fromEntries(order);
  } else if (typeof order.get === "function") {
    plainOrder = {
      id: order.get("id"),
      time: order.get("time"),
      detail: order.get("detail"),
      value: order.get("value"),
      cost_total: order.get("cost_total"),
      status: order.get("status")
    };
  } else {
    plainOrder = order;
  }
  
  const id = plainOrder.id || (typeof plainOrder.get === "function" ? plainOrder.get("id") : "") || "";
  const timeStr = plainOrder.time || (typeof plainOrder.get === "function" ? plainOrder.get("time") : "") || "";
  const val = plainOrder.value !== undefined ? plainOrder.value : ((typeof plainOrder.get === "function" ? plainOrder.get("value") : 0) || 0);
  const valFormatted = window.formatCurrency ? window.formatCurrency(val) : val + " đ";
  
  let itemsHtml = "";
  let itemsList = [];
  
  if (plainOrder.items) {
    try {
      let rawItems = typeof plainOrder.items.toJs === "function" ? plainOrder.items.toJs() : plainOrder.items;
      itemsList = Array.from(rawItems);
    } catch(e) {
      console.error("Error converting items:", e);
      itemsList = [];
    }
  }
  
  if (itemsList.length === 0) {
    // Fallback parsing for older orders
    let detailText = plainOrder.detail || (typeof plainOrder.get === "function" ? plainOrder.get("detail") : "") || "";
    let prodName = detailText;
    let qty = 1;
    
    if (detailText.includes("Xuất bán hàng: ")) {
      prodName = detailText.replace("Xuất bán hàng: ", "");
    } else if (detailText.includes("Nhập kho: ")) {
      prodName = detailText.replace("Nhập kho: ", "");
    } else if (detailText.includes("Xóa sản phẩm: ")) {
      prodName = detailText.replace("Xóa sản phẩm: ", "");
    } else if (detailText.includes("Xuất bán hàng giỏ hàng: ")) {
      prodName = detailText.replace("Xuất bán hàng giỏ hàng: ", "");
    }
    
    if (prodName.includes(" | Ghi chú: ")) {
      prodName = prodName.split(" | Ghi chú: ")[0];
    }
    
    if (prodName.includes(" (SL: ")) {
      const parts = prodName.split(" (SL: ");
      prodName = parts[0].trim();
      qty = parseInt(parts[1].replace(")", ""));
    }
    
    const pricePerUnit = val / (qty || 1);
    itemsList.push({
      name: prodName,
      quantity: qty,
      price: pricePerUnit
    });
  }
  
  for (let item of itemsList) {
    let name = "";
    let quantity = 1;
    let price = 0;
    
    if (item && typeof item.get === "function") {
      name = item.get("name") || "";
      quantity = item.get("quantity") !== undefined ? item.get("quantity") : 1;
      price = item.get("price") !== undefined ? item.get("price") : 0;
    } else if (item) {
      name = item.name || "";
      quantity = item.quantity !== undefined ? item.quantity : 1;
      price = item.price !== undefined ? item.price : 0;
    }
    
    const totalVal = price * quantity;
    const priceFormatted = window.formatCurrency ? window.formatCurrency(price) : price + " đ";
    const totalFormatted = window.formatCurrency ? window.formatCurrency(totalVal) : totalVal + " đ";
    
    itemsHtml += `
      <tr>
        <td style="padding: 5px 0; max-width: 130px; word-wrap: break-word;">${name}</td>
        <td style="padding: 5px 0; text-align: center;">${quantity}</td>
        <td style="padding: 5px 0; text-align: right;">${priceFormatted}</td>
        <td style="padding: 5px 0; text-align: right;">${totalFormatted}</td>
      </tr>
    `;
  }
  
  const printContainer = document.getElementById("print-receipt-section");
  if (!printContainer) return;
  
  const clerkName = window.getCurrentUserName ? window.getCurrentUserName() : "Nhân viên";
  
  printContainer.innerHTML = `
    <div style="text-align: center; margin-bottom: 15px;">
      <h2 style="margin: 0; font-size: 1.4rem; font-weight: bold; letter-spacing: 0.5px;">HETECH SYSTEM</h2>
      <p style="margin: 4px 0 2px; font-size: 0.85rem;">Đại lộ Công nghệ, TP. Hà Nội</p>
      <p style="margin: 0; font-size: 0.85rem;">Điện thoại: 0123.456.789</p>
      <h3 style="margin: 15px 0 5px; font-size: 1.1rem; font-weight: bold; border-top: 1px dashed #000; border-bottom: 1px dashed #000; padding: 6px 0;">HÓA ĐƠN BÁN LẺ</h3>
    </div>
    
    <div style="font-size: 0.85rem; margin-bottom: 12px; line-height: 1.4;">
      <div><strong>Mã đơn:</strong> ${id}</div>
      <div><strong>Thời gian:</strong> ${timeStr}</div>
      <div><strong>Thu ngân:</strong> ${clerkName}</div>
      <div><strong>Khách hàng:</strong> Khách mua lẻ</div>
    </div>
    
    <table style="width: 100%; border-collapse: collapse; font-size: 0.85rem; border-bottom: 1px dashed #000; margin-bottom: 10px;">
      <thead>
        <tr style="border-bottom: 1px dashed #000;">
          <th style="text-align: left; padding-bottom: 5px;">Mặt hàng</th>
          <th style="text-align: center; padding-bottom: 5px; width: 40px;">SL</th>
          <th style="text-align: right; padding-bottom: 5px; width: 80px;">Đơn giá</th>
          <th style="text-align: right; padding-bottom: 5px; width: 80px;">T.Tiền</th>
        </tr>
      </thead>
      <tbody>
        ${itemsHtml}
      </tbody>
    </table>
    
    <div style="text-align: right; font-size: 1rem; font-weight: bold; margin-bottom: 25px;">
      TỔNG CỘNG: ${valFormatted}
    </div>
    
    <div style="text-align: center; font-size: 0.8rem; border-top: 1px dashed #000; padding-top: 12px; font-style: italic;">
      Cảm ơn Quý khách! Hẹn gặp lại.<br>
      www.hetech.vn - POS Client
    </div>
  `;
  
  window.print();
}
window.printReceipt = printReceipt;

// ==========================================
// SAO LƯU DỮ LIỆU (LOCAL BACKUP AND RESTORE JS BRIDGE)
// ==========================================
function backupData() {
  if (window.runBackupProcess) {
    window.runBackupProcess();
  } else {
    showToast("Hệ thống Python chưa sẵn sàng sao lưu!", "error");
  }
}

function downloadBackupFile(jsonString, filename) {
  const blob = new Blob([jsonString], { type: "application/json" });
  fallbackDownload(blob, filename);
}
window.backupData = backupData;
window.downloadBackupFile = downloadBackupFile;

// ==========================================
// PHÍM TẮT HỆ THỐNG (KEYBOARD SHORTCUTS)
// ==========================================
document.addEventListener("keydown", function(e) {
  // 1. Ctrl + F: Focus ô tìm kiếm sản phẩm nhanh
  if (e.ctrlKey && e.key.toLowerCase() === 'f') {
    const tabProducts = document.getElementById("tab-products");
    const searchInput = document.getElementById("search-input");
    if (tabProducts && tabProducts.classList.contains("active-section") && searchInput) {
      e.preventDefault();
      searchInput.focus();
      searchInput.select();
      showToast("🔍 Đã kích hoạt bộ lọc tìm sản phẩm", "success");
    }
  }
  
  // 2. F2: Mở camera quét mã vạch
  if (e.key === "F2") {
    e.preventDefault();
    const dashboard = document.getElementById("dashboard-container");
    if (dashboard && !dashboard.classList.contains("hidden")) {
      openBarcodeScanner();
    }
  }
  
  // 3. ESC: Đóng mọi modal đang mở
  if (e.key === "Escape") {
    closeBarcodeScanner();
    const modals = ["quantity-modal", "modal-cancel-refund", "modal-exchange-product", "modal-manage-pin", "custom-modal"];
    modals.forEach(id => {
      const el = document.getElementById(id);
      if (el) el.classList.remove("open");
    });
    closeModal(); // Đóng modal custom
  }
});
