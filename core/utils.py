from datetime import datetime
import json
from pyscript import window, document
from state import store_service
from models import Product, User, Order

def format_currency(v):
    try:
        return f"{int(float(v)):,}".replace(",", ".") + " đ"
    except:
        return "0 đ"

def get_current_user_name():
    if store_service.current_user:
        return store_service.current_user.display_name
    return "Hệ thống"

def update_cart_badge():
    badge = document.getElementById("cart-badge")
    if badge:
        total_qty = sum(int(item.quantity) for item in store_service.cart)
        if total_qty > 0:
            badge.innerText = str(total_qty)
            badge.style.display = "inline-block"
        else:
            badge.innerText = "0"
            badge.style.display = "none"

def run_backup_process():
    try:
        backup_dict = {
            "products": [p.to_dict() for p in store_service.products],
            "orders": [o.to_dict() for o in store_service.orders],
            "deleted_products": [p.to_dict() for p in store_service.deleted_products],
            "accounts": [a.to_dict() for a in store_service.get_accounts()],
            "backup_time": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        }
        json_str = json.dumps(backup_dict, ensure_ascii=False, indent=2)
        filename = f"Hetech_Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        window.downloadBackupFile(json_str, filename)
        
        last_backup_time = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        window.localStorage.setItem('pyscript_last_backup_time', last_backup_time)
        
        status_el = document.getElementById("backup-status-text")
        if status_el:
            status_el.innerText = f"Bản sao lưu gần nhất lúc: {last_backup_time}"
            status_el.style.color = "#8b5cf6"
            
        if window.showToast:
            window.showToast("Đã xuất và tải xuống file sao lưu JSON an toàn!", "success")
    except Exception as e:
        print("Lỗi sao lưu:", e)
        window.showNotification(f"Lỗi sao lưu dữ liệu: {str(e)}")

async def restore_data_handler(event):
    file_list = event.target.files
    if len(file_list) == 0:
        return
    file = file_list.item(0)
    
    array_buffer = await file.arrayBuffer()
    data_bytes = array_buffer.to_bytes()
    
    try:
        backup = json.loads(data_bytes.decode('utf-8'))
        if "products" in backup and "orders" in backup:
            store_service.products.clear()
            store_service.products.extend([Product.from_dict(p) for p in backup["products"]])
            
            store_service.orders.clear()
            store_service.orders.extend([Order.from_dict(o) for o in backup["orders"]])
            
            store_service.deleted_products.clear()
            store_service.deleted_products.extend([Product.from_dict(p) for p in backup.get("deleted_products", [])])
            
            accounts = backup.get("accounts", [])
            store_service.clear_cart()
            
            store_service.save_products()
            store_service.save_orders()
            store_service.save_deleted()
            store_service.save_cart()
            
            if accounts:
                window.localStorage.setItem('pyscript_accounts_db', json.dumps([User.from_dict(a).to_dict() for a in accounts]))
                
            # Tránh circular imports bằng cách import tại runtime
            from product_ui import render_tables, render_deleted_table
            from order_ui import render_orders_table, render_cart
            
            render_tables()
            render_orders_table()
            render_deleted_table()
            render_cart()
            
            if window.showToast:
                window.showToast("Khôi phục toàn bộ dữ liệu thành công!", "success")
            else:
                window.showNotification("Khôi phục dữ liệu thành công!")
                
            status_el = document.getElementById("backup-status-text")
            if status_el:
                status_el.innerText = "Dữ liệu vừa được khôi phục thành công!"
                status_el.style.color = "#10b981"
        else:
            window.showNotification("Lỗi: Định dạng file sao lưu không hợp lệ!")
    except Exception as ex:
        print("Lỗi khôi phục:", ex)
        window.showNotification(f"Lỗi khi khôi phục: {str(ex)}")
        
    event.target.value = ""
