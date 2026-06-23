from pyscript import window, document
from state import store_service

def get_accounts():
    """Lấy danh sách tài khoản thông qua StoreService"""
    return store_service.get_accounts()

def do_login(e):
    """Xử lý đăng nhập sử dụng phương thức OOP"""
    username_el = document.getElementById("login-username")
    pin_el = document.getElementById("login-pin")
    error_el = document.getElementById("login-error")
    
    username = username_el.value.strip().lower() if username_el else ""
    pin = pin_el.value.strip() if pin_el else ""
    
    if not username or not pin:
        if error_el: error_el.innerText = "⚠ Vui lòng nhập đầy đủ tên đăng nhập và mã PIN!"
        return
    
    # Xác thực người dùng bằng OOP Service
    matched = store_service.authenticate(username, pin)
    
    if not matched:
        if error_el: error_el.innerText = "⚠ Sai tên đăng nhập hoặc mã PIN!"
        return
    
    # Đăng nhập thành công
    # Ẩn login, hiện dashboard
    document.getElementById("login-screen").classList.add("hidden")
    document.getElementById("dashboard-container").classList.remove("hidden")
    
    # Cập nhật sidebar
    sidebar_name = document.getElementById("sidebar-username")
    if sidebar_name: sidebar_name.innerText = matched.display_name
    
    sidebar_role = document.getElementById("sidebar-role-badge")
    if sidebar_role:
        if matched.has_manager_privilege():
            sidebar_role.innerHTML = '<span class="role-badge manager">Quản lý</span>'
        else:
            sidebar_role.innerHTML = '<span class="role-badge staff">Nhân viên</span>'
    
    # Reset form
    if username_el: username_el.value = ""
    if pin_el: pin_el.value = ""
    if error_el: error_el.innerText = ""
    
    # Áp dụng quyền và render dữ liệu
    apply_role_permissions()
    
    # Dynamic imports to avoid circular dependencies
    from product_ui import render_tables, render_deleted_table, check_low_stock_alerts
    from order_ui import render_orders_table
    
    render_tables()
    render_orders_table()
    render_deleted_table()
    check_low_stock_alerts()

def do_logout(e):
    """Xử lý đăng xuất"""
    store_service.logout()
    
    # Ẩn dashboard, hiện login
    document.getElementById("dashboard-container").classList.add("hidden")
    document.getElementById("login-screen").classList.remove("hidden")

def apply_role_permissions():
    """Hiện/ẩn các phần tử UI theo quyền quản lý"""
    is_manager = store_service.current_user.has_manager_privilege() if store_service.current_user else False
    
    # Tab Báo cáo - chỉ quản lý
    btn_reports = document.getElementById("btn-tab-reports")
    if btn_reports:
        if is_manager:
            btn_reports.classList.remove("hidden-by-role")
        else:
            btn_reports.classList.add("hidden-by-role")
    
    # Tab Tồn kho (Thùng rác) - chỉ quản lý
    btn_inventory = document.getElementById("btn-tab-inventory")
    if btn_inventory:
        if is_manager:
            btn_inventory.classList.remove("hidden-by-role")
        else:
            btn_inventory.classList.add("hidden-by-role")
    
    # Form thêm sản phẩm mới - chỉ quản lý
    add_form_card = document.getElementById("add-product-card")
    if add_form_card:
        if is_manager:
            add_form_card.classList.remove("hidden-by-role")
        else:
            add_form_card.classList.add("hidden-by-role")
    
    # Nút quản lý nhân sự
    manage_pin_btn = document.getElementById("manage-pin-btn")
    if manage_pin_btn:
        if is_manager:
            manage_pin_btn.classList.remove("hidden-by-role")
        else:
            manage_pin_btn.classList.add("hidden-by-role")

    # Ẩn/hiện cột giá vốn / giá bán theo vai trò
    for cell in document.querySelectorAll(".column-cost, .column-price"):
        if is_manager:
            cell.classList.remove("hidden-by-role")
        else:
            cell.classList.add("hidden-by-role")

    # Nếu nhân viên đang ở tab bị ẩn, chuyển về tab đơn hàng
    if not is_manager:
        window.switchDashboardTab("orders")
