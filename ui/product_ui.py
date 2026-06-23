import io
import pandas as pd
from pyscript import window, document
from state import store_service
from models import Product
from utils import format_currency

# Module-level UI State
current_modal_index = -1
current_modal_action = ""

def check_low_stock_alerts():
    low_stock_items = [p for p in store_service.products if int(p.quantity) < 5]
    if low_stock_items:
        names = ", ".join([p.name for p in low_stock_items[:2]])
        more = f" và {len(low_stock_items) - 2} mặt hàng khác" if len(low_stock_items) > 2 else ""
        if window.showToast:
            window.showToast(f"⚠️ Cảnh báo tồn kho thấp cho: {names}{more}!", "warning")

def add_product(e):
    name = document.getElementById("product-name").value.strip()
    cost_str = document.getElementById("product-cost").value.strip()
    price_str = document.getElementById("product-price").value.strip()
    qty_str = document.getElementById("product-quantity").value.strip()
    barcode_el = document.getElementById("product-barcode")
    barcode = barcode_el.value.strip() if barcode_el else ""
    
    if not name or not cost_str or not price_str or not qty_str:
        window.showNotification("Vui lòng điền đầy đủ thông tin Tên, Giá Vốn, Giá Bán và Số Lượng!")
        return

    try:
        cost_val = int(cost_str)
        price_val = int(price_str)
        qty_val = int(qty_str)
    except:
        window.showNotification("⚠ Lỗi nhập liệu: Giá vốn, Giá bán và Số lượng phải là số nguyên hợp lệ!")
        return

    # KIỂM TRA PHÁT HIỆN GIAN LẬN / SAI LỆCH DỮ LIỆU
    if cost_val < 0 or price_val < 0 or qty_val < 0:
        window.showNotification("⚠ CẢNH BÁO GIAN LẬN: Số lượng hoặc giá trị tiền nhập kho không được phép là số âm!")
        return

    if cost_val > price_val:
        window.showNotification("⚠ CẢNH BÁO GIAN LẬN: Giá vốn (giá nhập) không thể lớn hơn giá bán niêm yết! Việc bán dưới giá vốn sẽ gây thất thoát tài chính nghiêm trọng cho hệ thống.")
        return

    if qty_val > 1000000:
        window.showNotification("⚠ CẢNH BÁO BẤT THƯỜNG: Số lượng sản phẩm nhập kho vượt quá 1.000.000 cái. Vui lòng kiểm tra lại để tránh nhập nhầm hoặc hành vi gian lận kho hàng!")
        return

    if price_val == 0:
        window.showNotification("⚠ CẢNH BÁO GIAN LẬN: Giá bán niêm yết không thể bằng 0!")
        return

    if barcode:
        existing = store_service.check_barcode_exists(barcode)
        if existing:
            window.showNotification(f"⚠ Lỗi: Mã vạch '{barcode}' đã tồn tại trên hệ thống cho sản phẩm '{existing.name}'!")
            return
        
    store_service.add_product(name, cost_val, price_val, qty_val, barcode)
    render_tables()
    
    document.getElementById("product-name").value = ""
    document.getElementById("product-cost").value = ""
    document.getElementById("product-price").value = ""
    document.getElementById("product-quantity").value = ""
    if barcode_el:
        barcode_el.value = ""
        
    if window.showToast:
        window.showToast(f"Đã tạo mặt hàng '{name}' thành công!", "success")

def open_quantity_modal(index, action):
    global current_modal_index, current_modal_action
    current_modal_index = int(index)
    current_modal_action = str(action)
    
    p = store_service.products[current_modal_index]
    if action == "import":
        title = f"Nhập Thêm Kho: {p.name}"
        confirm_btn_color = "#10b981"
    elif action == "delete":
        title = f"Xóa Sản Phẩm: {p.name} (Tồn kho: {p.quantity})"
        confirm_btn_color = "#ef4444"
    else:
        title = f"Tạo Đơn Bán Xuất Kho: {p.name}"
        confirm_btn_color = "#3b82f6"
    
    document.getElementById("modal-title").innerText = title
    document.getElementById("modal-qty-input").value = ""
    document.getElementById("modal-confirm-btn").style.backgroundColor = confirm_btn_color
    document.getElementById("quantity-modal").classList.add("open")

def confirm_quantity_modal(e):
    global current_modal_index, current_modal_action
    qty_str = document.getElementById("modal-qty-input").value.strip()
    if not qty_str:
        window.showNotification("Vui lòng nhập số lượng thao tác!")
        return

    try:
        qty = int(qty_str)
    except:
        window.showNotification("⚠ Số lượng không hợp lệ!")
        return

    if qty <= 0:
        window.showNotification("⚠ Số lượng thao tác phải lớn hơn 0!")
        return

    if qty > 1000000:
        window.showNotification("⚠ CẢNH BÁO GIAN LẬN: Số lượng thao tác vượt quá 1.000.000 cái. Vui lòng xác minh lại thông tin giao dịch!")
        return
        
    p = store_service.products[current_modal_index]
    
    if current_modal_action == "import":
        store_service.import_stock(current_modal_index, qty)
        if window.showToast:
            window.showToast(f"Đã nhập thêm {qty} cái vào kho thành công!", "success")
        else:
            window.showNotification(f"Đã nhập thêm {qty} cái vào kho thành công!")
    elif current_modal_action == "export":
        if qty > p.quantity:
            window.showNotification(f"Thất bại! Kho thực tế chỉ còn {p.quantity} cái, không đủ để bán {qty} cái!")
            return
        
        new_order = store_service.export_stock(current_modal_index, qty)
        from order_ui import render_orders_table
        render_orders_table()
        
        if window.showToast:
            window.showToast(f"Đã xuất hóa đơn {new_order.id} thành công!", "success")
            if p.quantity < 5:
                window.showToast(f"⚠️ Sản phẩm '{p.name}' sắp hết hàng! (Còn {p.quantity} cái)", "error")
        else:
            window.showNotification(f"Đã xuất hóa đơn {new_order.id} thành công!")
            
    elif current_modal_action == "delete":
        if qty > p.quantity:
            window.showNotification(f"Thất bại! Kho chỉ còn {p.quantity} cái, không thể xóa {qty} cái!")
            return
        
        name = p.name
        store_service.delete_stock(current_modal_index, qty)
        render_deleted_table()
        if window.showToast:
            window.showToast(f"Đã xóa {qty} cái '{name}' thành công!", "success")
        else:
            window.showNotification(f"Đã xóa {qty} cái '{name}' thành công!")
        
    render_tables()
    document.getElementById("quantity-modal").classList.remove("open")

def delete_product(index):
    open_quantity_modal(index, "delete")

async def import_excel_handler(event):
    file_list = event.target.files
    if len(file_list) == 0:
        return
    file = file_list.item(0)
    
    status_el = document.getElementById("import-status-text")
    if status_el:
        status_el.innerText = "Đang đọc và xử lý file Excel..."
        status_el.style.color = "#3b82f6"
        
    array_buffer = await file.arrayBuffer()
    data_bytes = array_buffer.to_bytes()
    
    try:
        file_name = file.name.lower()
        if file_name.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(data_bytes))
        else:
            df = pd.read_excel(io.BytesIO(data_bytes), engine='openpyxl')
            
        col_mapping = {}
        for col in df.columns:
            col_cleaned = str(col).strip().lower()
            if col_cleaned in ['tên', 'tên sản phẩm', 'tên mặt hàng', 'name', 'product name', 'mặt hàng']:
                col_mapping['name'] = col
            elif col_cleaned in ['giá vốn', 'giá nhập', 'cost', 'import price', 'vốn']:
                col_mapping['cost'] = col
            elif col_cleaned in ['giá bán', 'giá niêm yết', 'price', 'retail price', 'bán']:
                col_mapping['price'] = col
            elif col_cleaned in ['số lượng', 'tồn kho', 'quantity', 'qty', 'stock', 'sl']:
                col_mapping['quantity'] = col
            elif col_cleaned in ['mã vạch', 'barcode', 'bar code', 'mã qr', 'qr code', 'mã']:
                col_mapping['barcode'] = col

        if 'name' not in col_mapping or 'price' not in col_mapping or 'quantity' not in col_mapping:
            window.showNotification("Lỗi: Định dạng file không đúng! Cần tối thiểu 3 cột: Tên, Giá Bán, Số Lượng.")
            if status_el:
                status_el.innerText = "Lỗi: File thiếu các cột bắt buộc!"
                status_el.style.color = "#ef4444"
            event.target.value = ""
            return
            
        added_count = 0
        updated_count = 0
        
        for index, row in df.iterrows():
            name_val = str(row[col_mapping['name']]).strip()
            if not name_val or name_val.lower() == "nan":
                continue
                
            try:
                price_val = int(float(str(row[col_mapping['price']]).replace('.', '').replace(',', '').strip()))
            except:
                price_val = 0
                
            try:
                qty_val = int(float(str(row[col_mapping['quantity']]).strip()))
            except:
                qty_val = 0
                
            cost_val = 0
            if 'cost' in col_mapping:
                try:
                    cost_val = int(float(str(row[col_mapping['cost']]).replace('.', '').replace(',', '').strip()))
                except:
                    cost_val = int(price_val * 0.7)
            else:
                cost_val = int(price_val * 0.7)

            # KIỂM TRA PHÁT HIỆN GIAN LẬN / SAI LỆCH DỮ LIỆU FILE EXCEL
            if price_val < 0 or qty_val < 0 or cost_val < 0:
                window.showNotification(f"⚠ CẢNH BÁO GIAN LẬN: Dòng {index + 2} trong file Excel chứa giá trị âm (Giá bán: {price_val}, Giá vốn: {cost_val}, Số lượng: {qty_val}). Hệ thống đã chặn tiến trình nhập file!")
                if status_el:
                    status_el.innerText = f"Lỗi gian lận: Dòng {index + 2} chứa giá trị âm!"
                    status_el.style.color = "#ef4444"
                event.target.value = ""
                return

            if cost_val > price_val:
                window.showNotification(f"⚠ CẢNH BÁO GIAN LẬN: Dòng {index + 2} trong file Excel '{name_val}' có Giá vốn ({cost_val} đ) lớn hơn Giá bán ({price_val} đ)! Tiến trình nhập file bị hủy bỏ để bảo vệ an toàn tài chính.")
                if status_el:
                    status_el.innerText = f"Lỗi gian lận: Dòng {index + 2} có Giá vốn > Giá bán!"
                    status_el.style.color = "#ef4444"
                event.target.value = ""
                return

            if qty_val > 1000000:
                window.showNotification(f"⚠ CẢNH BÁO BẤT THƯỜNG: Dòng {index + 2} '{name_val}' yêu cầu số lượng nhập quá lớn ({qty_val} cái). Tiến trình nhập file bị hủy bỏ.")
                if status_el:
                    status_el.innerText = f"Lỗi: Số lượng ở dòng {index + 2} quá lớn!"
                    status_el.style.color = "#ef4444"
                event.target.value = ""
                return
                
            barcode_val = ""
            if 'barcode' in col_mapping:
                barcode_val = str(row[col_mapping['barcode']]).strip().split('.')[0]
                if barcode_val.lower() == "nan":
                    barcode_val = ""
                    
            matched_idx = -1
            for idx, p in enumerate(store_service.products):
                if p.name.strip() == name_val or (barcode_val and p.barcode.strip() == barcode_val):
                    matched_idx = idx
                    break
                    
            if matched_idx != -1:
                store_service.products[matched_idx].cost = cost_val
                store_service.products[matched_idx].price = price_val
                store_service.products[matched_idx].update_stock(qty_val)
                if barcode_val:
                    store_service.products[matched_idx].barcode = barcode_val
                updated_count += 1
            else:
                store_service.products.append(Product(
                    name=name_val,
                    cost=cost_val,
                    price=price_val,
                    quantity=qty_val,
                    barcode=barcode_val
                ))
                added_count += 1
                
        store_service.save_products()
        render_tables()
        
        msg = f"Nhập Excel thành công! Đã tạo mới {added_count} sản phẩm và cộng dồn tồn kho {updated_count} sản phẩm."
        if window.showToast:
            window.showToast(msg, "success")
        else:
            window.showNotification(msg)
            
        if status_el:
          status_el.innerText = f"Đã nhập thành công {added_count + updated_count} sản phẩm!"
          status_el.style.color = "#10b981"
          
    except Exception as ex:
        print("Lỗi import file:", ex)
        window.showNotification(f"Lỗi khi đọc file Excel/CSV: {str(ex)}")
        if status_el:
            status_el.innerText = "Lỗi xử lý tệp tin!"
            status_el.style.color = "#ef4444"
            
    event.target.value = ""

def handle_scanned_barcode(barcode):
    barcode = str(barcode).strip()
    matched_idx = -1
    for idx, p in enumerate(store_service.products):
        if p.barcode.strip() == barcode:
            matched_idx = idx
            break
            
    if matched_idx != -1:
        tab_cart = document.getElementById("tab-cart")
        is_cart_active = tab_cart and tab_cart.classList.contains("active-section")
        if is_cart_active:
            from order_ui import add_to_cart
            add_to_cart(matched_idx)
        else:
            window.openQuantityModal(matched_idx, "export")
    else:
        window.showNotification(f"Không tìm thấy sản phẩm có mã vạch: '{barcode}'")

def render_tables():
    total_qty = sum(int(p.quantity) for p in store_service.products)
    total_types = len(store_service.products)
    revenue_bar = sum(float(o.value) for o in store_service.orders if o.is_revenue_generating())
    
    el_qty = document.getElementById("total-products-qty")
    if el_qty: el_qty.innerText = f"{total_qty} cái"
    
    el_count = document.getElementById("total-products-count")
    if el_count: el_count.innerText = f"{total_types} dòng"
    
    el_val = document.getElementById("total-products-value")
    if el_val: el_val.innerText = format_currency(revenue_bar)

    tbody = document.getElementById("product-tbody")
    if tbody:
        tbody.innerHTML = ""
        search_el = document.getElementById("search-input")
        search_q = search_el.value.lower() if search_el else ""
        
        is_manager = store_service.current_user.has_manager_privilege() if store_service.current_user else False
        
        for idx, p in enumerate(store_service.products):
            if search_q and search_q not in p.name.lower() and (not p.barcode or search_q not in p.barcode.lower()):
                continue
            
            qty = int(p.quantity)
            tr = document.createElement("tr")
            if qty < 5:
                tr.classList.add("low-stock-row")
                
            barcode_str = f"<small style='color: #64748b; font-weight: normal; font-size: 0.8rem; display: block;'><i class='fa-solid fa-barcode'></i> {p.barcode}</small>" if p.barcode else ""
            
            if is_manager:
                tr.innerHTML = f"""
                    <td style="font-weight: 500;">{p.name or 'Không tên'}{barcode_str}</td>
                    <td class="column-cost" style="color: #f59e0b; font-weight:600;">{format_currency(p.cost)}</td>
                    <td class="column-price" style="color: #10b981; font-weight: 600;">{format_currency(p.price)}</td>
                    <td style="font-weight: 700;">{qty} cái { '⚠️' if qty < 5 else '' }</td>
                    <td>
                        <button class="action-btn" style="background-color: #10b981;" onclick="openQuantityModal({idx}, 'import')"><i class="fa-solid fa-square-plus"></i> Nhập</button>
                        <button class="action-btn" style="background-color: #3b82f6;" onclick="openQuantityModal({idx}, 'export')"><i class="fa-solid fa-cart-arrow-down"></i> Bán</button>
                        <button class="action-btn" style="background-color: #f59e0b;" onclick="addToCart({idx})"><i class="fa-solid fa-cart-plus"></i> Giỏ</button>
                        <button class="action-btn" style="background-color: #ef4444;" onclick="deleteProduct({idx})"><i class="fa-solid fa-trash-can"></i> Xóa</button>
                    </td>
                """
            else:
                tr.innerHTML = f"""
                    <td style="font-weight: 500;">{p.name or 'Không tên'}{barcode_str}</td>
                    <td class="column-cost" style="color: #94a3b8;">---</td>
                    <td class="column-price" style="color: #94a3b8;">---</td>
                    <td style="font-weight: 700;">{qty} cái { '⚠️' if qty < 5 else '' }</td>
                    <td>
                        <button class="action-btn" style="background-color: #3b82f6;" onclick="openQuantityModal({idx}, 'export')"><i class="fa-solid fa-cart-arrow-down"></i> Bán</button>
                        <button class="action-btn" style="background-color: #f59e0b;" onclick="addToCart({idx})"><i class="fa-solid fa-cart-plus"></i> Giỏ</button>
                    </td>
                """
            tbody.appendChild(tr)
            
    from dashboard_ui import render_reports
    render_reports()

def render_deleted_table():
    tbody = document.getElementById("deleted-tbody")
    if not tbody: return
    tbody.innerHTML = ""
    for p in reversed(store_service.deleted_products):
        cost_val = float(p.cost)
        qty_val = int(p.quantity)
        loss_val = cost_val * qty_val
        
        tr = document.createElement("tr")
        tr.innerHTML = f"""
            <td style="font-weight:500;">{p.name}</td>
            <td>{format_currency(cost_val)}</td>
            <td style="color:#ef4444; font-weight:700;">{qty_val} cái</td>
            <td style="color:#ef4444; font-weight:700;">{format_currency(loss_val)}</td>
        """
        tbody.appendChild(tr)
    from dashboard_ui import render_reports
    render_reports()

def handle_search_product(e):
    render_tables()
