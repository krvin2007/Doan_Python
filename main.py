from pyodide.ffi import create_proxy
from pyscript import window, document

# Khởi tạo state & dịch vụ
from state import store_service

# Import các module chức năng UI
from auth import do_login, do_logout
from product_ui import (
    add_product, confirm_quantity_modal, open_quantity_modal,
    delete_product, import_excel_handler, handle_scanned_barcode,
    render_tables, render_deleted_table, handle_search_product
)
from order_ui import (
    render_orders_table, open_cancel_modal, submit_cancel_request,
    open_exchange_modal, submit_exchange_request, approve_refund,
    approve_exchange, add_to_cart, change_cart_qty, remove_from_cart,
    clear_cart_confirm, checkout_cart, render_cart, get_order_by_id,
    handle_search_order
)
from dashboard_ui import render_reports, get_report_export_data
from employee_ui import open_pin_modal, save_pin_changes
from utils import format_currency, run_backup_process, restore_data_handler, get_current_user_name

# Liên kết danh sách để giữ tương thích ngược
products = store_service.products
orders = store_service.orders
deleted_products = store_service.deleted_products
cart = store_service.cart

def main():
    # Load dữ liệu từ LocalStorage
    store_service.load_all_data()
    
    # Render dữ liệu ban đầu
    render_tables()
    render_orders_table()
    render_deleted_table()
    render_cart()
    
    # Đăng ký các bộ lắng nghe sự kiện DOM
    if document.getElementById("add-btn"): 
        document.getElementById("add-btn").addEventListener("click", create_proxy(add_product))
    if document.getElementById("search-input"): 
        document.getElementById("search-input").addEventListener("input", create_proxy(handle_search_product))
    if document.getElementById("search-order"): 
        document.getElementById("search-order").addEventListener("input", create_proxy(handle_search_order))
    if document.getElementById("modal-confirm-btn"): 
        document.getElementById("modal-confirm-btn").addEventListener("click", create_proxy(confirm_quantity_modal))
        
    if document.getElementById("filter-status"): 
        document.getElementById("filter-status").addEventListener("change", create_proxy(lambda e: render_orders_table()))
    if document.getElementById("filter-category"): 
        document.getElementById("filter-category").addEventListener("change", create_proxy(lambda e: render_orders_table()))
    
    if document.getElementById("cancel-submit-btn"): 
        document.getElementById("cancel-submit-btn").addEventListener("click", create_proxy(submit_cancel_request))
    if document.getElementById("exchange-submit-btn"): 
        document.getElementById("exchange-submit-btn").addEventListener("click", create_proxy(submit_exchange_request))
    if document.getElementById("login-btn"):
        document.getElementById("login-btn").addEventListener("click", create_proxy(do_login))
    if document.getElementById("login-pin"):
        document.getElementById("login-pin").addEventListener("keypress", create_proxy(lambda e: do_login(e) if e.key == "Enter" else None))
    if document.getElementById("logout-btn"):
        document.getElementById("logout-btn").addEventListener("click", create_proxy(do_logout))
    if document.getElementById("pin-save-btn"):
        document.getElementById("pin-save-btn").addEventListener("click", create_proxy(save_pin_changes))
        
    if document.getElementById("import-excel-file"):
        document.getElementById("import-excel-file").addEventListener("change", create_proxy(import_excel_handler))
    if document.getElementById("restore-file-input"):
        document.getElementById("restore-file-input").addEventListener("change", create_proxy(restore_data_handler))

    # Đăng ký các hàm vào window Javascript proxy
    window.openQuantityModal = create_proxy(open_quantity_modal)
    window.deleteProduct = create_proxy(delete_product)
    window.openCancelModal = create_proxy(open_cancel_modal)
    window.openExchangeModal = create_proxy(open_exchange_modal)
    window.approveRefund = create_proxy(approve_refund)
    window.approveExchange = create_proxy(approve_exchange)
    window.openPinModal = create_proxy(open_pin_modal)
    window.do_login = create_proxy(do_login)
    window.do_logout = create_proxy(do_logout)
    window.get_report_export_data = create_proxy(get_report_export_data)
    
    window.handleScannedBarcode = create_proxy(handle_scanned_barcode)
    window.runBackupProcess = create_proxy(run_backup_process)
    window.formatCurrency = create_proxy(format_currency)
    window.getOrderById = create_proxy(get_order_by_id)
    window.getCurrentUserName = create_proxy(get_current_user_name)
    
    # Đăng ký các hàm giỏ hàng
    window.addToCart = create_proxy(add_to_cart)
    window.changeCartQty = create_proxy(change_cart_qty)
    window.removeFromCart = create_proxy(remove_from_cart)
    window.clearCartConfirm = create_proxy(clear_cart_confirm)
    window.checkoutCart = create_proxy(checkout_cart)
    window.renderCart = create_proxy(render_cart)
    
    # Ẩn màn hình chờ tải PyScript
    if window.pyScriptLoaded:
        window.pyScriptLoaded()

if __name__ == "__main__":
    import asyncio
    
    async def run():
        # Đợi các file giao diện mẫu (HTML templates) được tải xong vào DOM
        while not getattr(window, "templatesLoaded", False):
            await asyncio.sleep(0.05)
        main()
        
    asyncio.ensure_future(run())
