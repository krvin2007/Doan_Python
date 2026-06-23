from pyodide.ffi import create_proxy
from pyscript import window, document
from state import store_service
from utils import format_currency, update_cart_badge

# Module-level UI State
current_return_order_id = ""

def get_order_by_id(oid):
    for o in store_service.orders:
        if o.id == oid:
            return o
    return None

def render_orders_table():
    tbody = document.getElementById("orders-tbody")
    if not tbody: return
    tbody.innerHTML = ""
    
    filter_el = document.getElementById("filter-status")
    status_filter = filter_el.value if filter_el else "all"
    
    category_el = document.getElementById("filter-category")
    category_filter = category_el.value.lower() if category_el else "all"
    
    search_el = document.getElementById("search-order")
    search_q = search_el.value.lower() if search_el else ""
    
    status_map = {
        "paid": {"text": "Đã thanh toán", "class": "badge-paid"},
        "kiemtuan": {"text": "Kiểm kho", "class": "badge-kiemtuan"},
        "return_pending": {"text": "Chờ duyệt hoàn tiền", "class": "badge-return"},
        "exchange_pending": {"text": "Chờ duyệt đổi hàng", "class": "badge-exchange"},
        "refunded": {"text": "Đã hoàn trả kho", "class": "badge-refunded"}
    }
    
    for o in reversed(store_service.orders):
        status_current = o.status
        order_detail = o.detail
        
        if status_filter != "all" and status_current != status_filter:
            continue
            
        if category_filter != "all" and category_filter not in order_detail.lower():
            continue
            
        if search_q and (search_q not in o.id.lower() and search_q not in order_detail.lower()):
            continue
            
        st = status_map.get(status_current, {"text": status_current, "class": ""})
        
        is_manager = store_service.current_user.has_manager_privilege() if store_service.current_user else False
        print_btn = f"""
            <button class="action-btn print-btn" style="background-color: #64748b; margin-right: 4px;" onclick="printReceipt('{o.id}')">
                <i class="fa-solid fa-print"></i> In HĐ
            </button>
        """
        
        if o.is_completed() or status_current == 'kiemtuan':
            if is_manager:
                action_html = f"""
                    {print_btn}
                    <button class="action-btn cancel-btn" onclick="openCancelModal('{o.id}')">
                        <i class="fa-solid fa-circle-xmark"></i> Hủy
                    </button>
                    <button class="action-btn exchange-btn" onclick="openExchangeModal('{o.id}')">
                        <i class="fa-solid fa-arrows-rotate"></i> Đổi
                    </button>
                """
            else:
                action_html = print_btn
        elif status_current == 'return_pending':
            if is_manager:
                action_html = f"""
                    {print_btn}
                    <button class="action-btn approve-btn" onclick="approveRefund('{o.id}')">
                        <i class="fa-solid fa-check"></i> Duyệt hoàn
                    </button>
                """
            else:
                action_html = f"""{print_btn}<span style="color:#f59e0b; font-size:12px; display:block; margin-top:4px;">Chờ duyệt hoàn</span>"""
        elif status_current == 'exchange_pending':
            if is_manager:
                action_html = f"""
                    {print_btn}
                    <button class="action-btn approve-btn" onclick="approveExchange('{o.id}')">
                        <i class="fa-solid fa-check"></i> Duyệt đổi
                    </button>
                """
            else:
                action_html = f"""{print_btn}<span style="color:#f59e0b; font-size:12px; display:block; margin-top:4px;">Chờ duyệt đổi</span>"""
        else:
            action_html = f"""{print_btn}<span style="color:#64748b; font-size:12px; display:block; margin-top:4px;">Đã đóng</span>"""

        tr = document.createElement("tr")
        tr.innerHTML = f"""
            <td style="color: #64748b; font-size: 0.85rem;">{o.time}</td>
            <td style="font-weight: 700; color: #1e293b;">{o.id}</td>
            <td>{order_detail}</td>
            <td style="font-weight: 700; color: #1e293b;">{format_currency(o.value)}</td>
            <td><span class="gcp-badge {st['class']}">{st['text']}</span></td>
            <td>{action_html}</td>
        """
        tbody.appendChild(tr)
        
    from dashboard_ui import render_reports
    render_reports()

def open_cancel_modal(oid):
    global current_return_order_id
    current_return_order_id = oid
    document.getElementById("cancel-modal-oid").innerText = oid
    document.getElementById("cancel-reason-text").value = ""
    if document.getElementById("cancel-error-msg"):
        document.getElementById("cancel-error-msg").innerText = ""
    document.getElementById("modal-cancel-refund").classList.add("open")

def submit_cancel_request(e):
    global current_return_order_id
    reason = document.getElementById("cancel-reason-text").value.strip()
    
    if not reason:
        if document.getElementById("cancel-error-msg"):
            document.getElementById("cancel-error-msg").innerText = "⚠ Vui lòng nhập lý do hủy đơn hàng!"
        return
        
    store_service.submit_cancel_request(current_return_order_id, reason)
    render_orders_table()
    document.getElementById("modal-cancel-refund").classList.remove("open")

def open_exchange_modal(oid):
    global current_return_order_id
    current_return_order_id = oid
    document.getElementById("exchange-modal-oid").innerText = oid
    document.getElementById("exchange-reason-text").value = ""
    if document.getElementById("exchange-error-msg"):
        document.getElementById("exchange-error-msg").innerText = ""
    document.getElementById("modal-exchange-product").classList.add("open")

def submit_exchange_request(e):
    global current_return_order_id
    reason = document.getElementById("exchange-reason-text").value.strip()
    
    if not reason:
        if document.getElementById("exchange-error-msg"):
            document.getElementById("exchange-error-msg").innerText = "⚠ Vui lòng nhập lý do đổi hàng lỗi!"
        return
        
    store_service.submit_exchange_request(current_return_order_id, reason)
    render_orders_table()
    document.getElementById("modal-exchange-product").classList.remove("open")

def perform_approve_refund(order_id):
    store_service.approve_refund(order_id)
    render_orders_table()
    window.showNotification("Đã duyệt hoàn tiền thành công!")

def approve_refund(order_id):
    def callback():
        perform_approve_refund(order_id)
    window.showModal("Bạn chắc chắn muốn duyệt hoàn tiền cho đơn hàng này?", create_proxy(callback))

def approve_exchange(oid):
    if window.confirm(f"Phê duyệt ĐỔI TRẢ HÀNG cho đơn {oid}? Hệ thống sẽ ghi nhận chuyển đổi thành công."):
        store_service.approve_exchange(oid)
        render_orders_table()

def add_to_cart(index):
    index = int(index)
    p = store_service.products[index]
    
    res = store_service.add_to_cart(index)
    if res == "out_of_stock":
        if window.showToast:
            window.showToast("⚠ Sản phẩm đã hết hàng!", "error")
        else:
            window.showNotification("⚠ Sản phẩm đã hết hàng!")
        return
    elif res == "limit_exceeded":
        msg = f"⚠ Không thể thêm! Giỏ hàng đã đạt giới hạn tồn kho ({p.quantity} cái)."
        if window.showToast:
            window.showToast(msg, "warning")
        else:
            window.showNotification(msg)
        return

    update_cart_badge()
    render_cart()
    if window.showToast:
        window.showToast(f"Đã thêm 1 '{p.name}' vào giỏ hàng!", "success")

def change_cart_qty(index, diff):
    index = int(index)
    diff = int(diff)
    item = store_service.cart[index]
    
    res = store_service.change_cart_qty(index, diff)
    if res == "product_not_found":
        if window.showToast:
            window.showToast("⚠ Sản phẩm không còn tồn tại trên hệ thống!", "error")
        return
    elif res == "removed":
        if window.showToast:
            window.showToast(f"Đã xóa '{item.name}' khỏi giỏ hàng.", "info")
    elif res == "limit_exceeded":
        prod_found = next((prod for prod in store_service.products if prod.name == item.name), None)
        stock_qty = prod_found.quantity if prod_found else 0
        msg = f"⚠ Số lượng yêu cầu vượt quá tồn kho thực tế ({stock_qty} cái)!"
        if window.showToast:
            window.showToast(msg, "warning")
        else:
            window.showNotification(msg)
        return
        
    update_cart_badge()
    render_cart()

def remove_from_cart(index):
    index = int(index)
    name = store_service.remove_from_cart(index)
    update_cart_badge()
    render_cart()
    if window.showToast:
        window.showToast(f"Đã xóa '{name}' khỏi giỏ hàng.", "info")

def clear_cart_confirm(e=None):
    def callback():
        store_service.clear_cart()
        update_cart_badge()
        render_cart()
        if window.showToast:
            window.showToast("Đã xóa toàn bộ giỏ hàng.", "success")
    window.showModal("Bạn chắc chắn muốn xóa toàn bộ giỏ hàng?", create_proxy(callback))

def checkout_cart(e=None):
    if not store_service.cart:
        if window.showToast:
            window.showToast("Giỏ hàng đang trống!", "error")
        return

    insufficient_items = []
    for item in store_service.cart:
        prod_found = next((p for p in store_service.products if p.name == item.name), None)
        if not prod_found:
            insufficient_items.append(f"'{item.name}' (không tìm thấy trong kho)")
        else:
            if item.quantity > prod_found.quantity:
                insufficient_items.append(f"'{item.name}' (cần {item.quantity}, tồn {prod_found.quantity})")

    if insufficient_items:
        msg = "⚠ Lỗi tồn kho không đủ:\n" + "\n".join(insufficient_items)
        window.showNotification(msg)
        return

    checkout_status_el = document.getElementById("cart-checkout-status")
    checkout_status = checkout_status_el.value if checkout_status_el else "paid"
    
    note_el = document.getElementById("cart-checkout-note")
    note_val = note_el.value.strip() if note_el else ""

    new_order = store_service.checkout_cart(checkout_status, note_val)
    
    from product_ui import render_tables, check_low_stock_alerts
    render_tables()
    render_orders_table()
    render_cart()
    
    if window.showToast:
        window.showToast(f"Đã xuất hóa đơn {new_order.id} cho giỏ hàng thành công!", "success")
        check_low_stock_alerts()
    else:
        window.showNotification(f"Đã xuất hóa đơn {new_order.id} cho giỏ hàng thành công!")
        
    window.switchDashboardTab("orders")

def render_cart():
    content = document.getElementById("cart-content")
    if not content:
        return
    
    update_cart_badge()
    
    if not store_service.cart:
        content.innerHTML = """
            <div style="text-align: center; padding: 3rem 1rem; color: #64748b;">
                <i class="fa-solid fa-basket-shopping" style="font-size: 4rem; color: #cbd5e1; margin-bottom: 1.5rem; display: block;"></i>
                <h3 style="font-size: 1.25rem; color: #475569; margin-bottom: 0.5rem;">Giỏ hàng của bạn đang trống</h3>
                <p style="font-size: 0.9rem; margin-bottom: 1.5rem;">Vui lòng quay lại tab "Mặt Hàng Web" để chọn sản phẩm thêm vào giỏ.</p>
                <button class="action-btn" style="background-color: #3b82f6; padding: 10px 20px; font-size: 14px;" onclick="window.switchDashboardTab('products')">
                    <i class="fa-solid fa-arrow-left"></i> Xem Mặt Hàng
                </button>
            </div>
        """
        return

    tbody_html = ""
    total_value = 0
    for idx, item in enumerate(store_service.cart):
        item_qty = item.quantity
        item_price = item.price
        item_total = item_price * item_qty
        total_value += item_total
        
        barcode_str = f"<small style='color: #64748b; font-size: 0.85rem; display: block;'><i class='fa-solid fa-barcode'></i> {item.barcode}</small>" if item.barcode else ""
        
        prod_found = next((p for p in store_service.products if p.name == item.name), None)
        stock_qty = prod_found.quantity if prod_found else 0
        
        tbody_html += f"""
            <tr>
                <td style="font-weight: 500;">
                    {item.name}{barcode_str}
                    <small style="color: #64748b; display: block;">Tồn kho: {stock_qty} cái</small>
                </td>
                <td style="color: #10b981; font-weight: 600; white-space: nowrap;">{format_currency(item_price)}</td>
                <td>
                    <div style="display: inline-flex; align-items: center; border: 1px solid #cbd5e1; border-radius: 6px; overflow: hidden; background: #fff;">
                        <button style="border: none; background: #f1f5f9; width: 28px; height: 28px; font-weight: bold; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.2s;" onclick="changeCartQty({idx}, -1)">-</button>
                        <span style="width: 36px; text-align: center; font-weight: 700; font-size: 0.9rem; color: #1e293b;">{item_qty}</span>
                        <button style="border: none; background: #f1f5f9; width: 28px; height: 28px; font-weight: bold; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.2s;" onclick="changeCartQty({idx}, 1)">+</button>
                    </div>
                </td>
                <td style="font-weight: 700; color: #1e293b; white-space: nowrap;">{format_currency(item_total)}</td>
                <td>
                    <button class="action-btn" style="background-color: #ef4444; padding: 6px 12px; font-size: 12px; white-space: nowrap;" onclick="removeFromCart({idx})">
                        <i class="fa-solid fa-trash-can"></i> Xóa
                    </button>
                </td>
            </tr>
        """
        
    total_types = len(store_service.cart)
    total_qty = sum(item.quantity for item in store_service.cart)

    content.innerHTML = f"""
        <div style="display: grid; grid-template-columns: 63% 37%; gap: 1.5rem; margin-top: 1.5rem;">
            <div class="table-container" style="margin-top: 0;">
                <table style="width: 100%;">
                    <thead>
                        <tr>
                            <th width="35%">Sản Phẩm</th>
                            <th width="18%" style="white-space: nowrap;">Đơn Giá</th>
                            <th width="20%" style="white-space: nowrap; text-align: center;">Số Lượng</th>
                            <th width="17%" style="white-space: nowrap;">Thành Tiền</th>
                            <th width="10%" style="white-space: nowrap;">Thao Tác</th>
                        </tr>
                    </thead>
                    <tbody>
                        {tbody_html}
                    </tbody>
                </table>
            </div>
            
            <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.25rem; display: flex; flex-direction: column; gap: 1.25rem;">
                <h4 style="font-size: 1.1rem; font-weight: 700; color: #1e293b; border-bottom: 1px dashed #cbd5e1; padding-bottom: 0.75rem; margin: 0;">
                    <i class="fa-solid fa-receipt" style="color: #64748b;"></i> Tóm Tắt Thanh Toán
                </h4>
                
                <div style="display: flex; flex-direction: column; gap: 0.75rem; font-size: 0.95rem;">
                    <div style="display: flex; justify-content: space-between; color: #475569; gap: 0.5rem;">
                        <span style="white-space: nowrap;">Số loại sản phẩm:</span>
                        <span style="font-weight: 600; color: #1e293b; white-space: nowrap;">{total_types} loại</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; color: #475569; gap: 0.5rem;">
                        <span style="white-space: nowrap;">Tổng số lượng:</span>
                        <span style="font-weight: 600; color: #1e293b; white-space: nowrap;">{total_qty} cái</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 1.1rem; font-weight: bold; border-top: 1px solid #e2e8f0; padding-top: 0.75rem; margin-top: 0.5rem; gap: 0.5rem;">
                        <span style="color: #1e293b; white-space: nowrap;">TỔNG CỘNG:</span>
                        <span style="color: #10b981; white-space: nowrap;">{format_currency(total_value)}</span>
                    </div>
                </div>
                
                <div style="display: flex; flex-direction: column; gap: 0.5rem; margin-top: 0.5rem;">
                    <label for="cart-checkout-status" style="font-size: 0.8rem; font-weight: 700; color: #475569; white-space: nowrap;">HÌNH THỨC XUẤT KHO:</label>
                    <select id="cart-checkout-status" class="gcp-select" style="width: 100%; height: 42px; border-radius: 8px; font-weight: 600; padding: 0 0.75rem;">
                        <option value="paid">Đã thanh toán (Xuất bán lẻ)</option>
                        <option value="kiemtuan">Kiểm kho (Tạm xuất nội bộ)</option>
                    </select>
                </div>

                <div style="display: flex; flex-direction: column; gap: 0.5rem;">
                    <label for="cart-checkout-note" style="font-size: 0.8rem; font-weight: 700; color: #475569; white-space: nowrap;">GHI CHÚ ĐƠN HÀNG (TÙY CHỌN):</label>
                    <textarea id="cart-checkout-note" rows="2" class="gcp-select" style="width: 100%; height: auto; resize: none; padding: 0.5rem 0.75rem; border-radius: 8px;" placeholder="Nhập ghi chú..."></textarea>
                </div>
                
                <div style="margin-top: 1rem; display: flex; flex-direction: column; gap: 0.75rem;">
                    <button class="action-btn" style="background-color: #10b981; width: 100%; padding: 12px; font-size: 15px; display: flex; align-items: center; justify-content: center; gap: 0.5rem; font-weight: bold; border-radius: 10px;" onclick="checkoutCart()">
                        <i class="fa-solid fa-credit-card"></i> THANH TOÁN NGAY
                    </button>
                    <button class="action-btn" style="background-color: #64748b; width: 100%; padding: 8px; font-size: 13px; display: flex; align-items: center; justify-content: center; gap: 0.5rem;" onclick="clearCartConfirm()">
                        <i class="fa-solid fa-circle-xmark"></i> Xóa Hết Giỏ Hàng
                    </button>
                </div>
            </div>
        </div>
    """

def handle_search_order(e):
    render_orders_table()
