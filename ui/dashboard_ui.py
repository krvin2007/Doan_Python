from datetime import datetime
import io
import base64
import matplotlib.pyplot as plt
import pandas as pd
from pyscript import window, document
from state import store_service
from utils import format_currency

def render_dashboard_charts():
    # 1. Biểu đồ cột: Doanh thu theo mặt hàng
    product_sales = {}
    for o in store_service.orders:
        if o.is_revenue_generating():
            if o.items:
                for item in o.items:
                    product_sales[item.name] = product_sales.get(item.name, 0) + (float(item.price) * int(item.quantity))
            else:
                detail = o.detail
                val = float(o.value)
                if "Xuất bán hàng: " in detail:
                    prod_part = detail.replace("Xuất bán hàng: ", "")
                    if " | Lý do" in prod_part:
                        prod_part = prod_part.split(" | Lý do")[0]
                    if " (SL: " in prod_part:
                        prod_name = prod_part.split(" (SL: ")[0].strip()
                    else:
                        prod_name = prod_part.strip()
                    product_sales[prod_name] = product_sales.get(prod_name, 0) + val

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    if product_sales:
        names = list(product_sales.keys())
        values = list(product_sales.values())
        # Cắt ngắn tên quá dài
        short_names = [n[:12] + '..' if len(n) > 12 else n for n in names]
        values_m = [v / 1e6 for v in values] # Đổi sang Triệu VNĐ
        bars = ax.bar(short_names, values_m, color='#3b82f6', width=0.55, edgecolor='#2563eb', linewidth=1)
        ax.set_ylabel('Doanh thu (triệu đ)', fontsize=9, fontweight='bold', color='#475569')
        ax.set_title('DOANH THU THEO MẶT HÀNG', fontsize=11, fontweight='bold', color='#1e293b', pad=15)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#cbd5e1')
        ax.spines['bottom'].set_color('#cbd5e1')
        ax.tick_params(axis='both', colors='#475569', labelsize=8)
        ax.grid(axis='y', linestyle='--', alpha=0.3)
        
        # Thêm nhãn số liệu trên đầu mỗi cột
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.1f}M',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),  
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=7.5, color='#475569', weight='bold')
    else:
        ax.text(0.5, 0.5, 'Chưa có dữ liệu bán lẻ phát sinh', 
            horizontalalignment='center', verticalalignment='center',
            fontsize=11, color='#94a3b8', style='italic')
        ax.set_axis_off()
        
    plt.tight_layout()
    try:
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        img_el = document.getElementById("chart-revenue")
        if img_el:
            img_el.src = f"data:image/png;base64,{img_str}"
            img_el.style.display = "block"
    except Exception as e:
        print("Error saving chart1:", e)

    # 2. Biểu đồ tròn: Cơ cấu doanh thu theo dòng sản phẩm
    fig2, ax2 = plt.subplots(figsize=(6.5, 4.2))
    
    cat_sales = {}
    for o in store_service.orders:
        if o.is_revenue_generating():
            detail = o.detail
            val = float(o.value)
            # Phân nhóm theo sản phẩm lẻ (hoặc giỏ hàng gồm nhiều món)
            if "Giỏ hàng" in detail or "," in detail:
                cat = "Giỏ hàng tổng hợp"
            elif "Kiểm kho" in detail or o.status == 'kiemtuan':
                cat = "Xuất kiểm kho"
            else:
                cat = "Sản phẩm đơn lẻ"
            cat_sales[cat] = cat_sales.get(cat, 0.0) + val

    if cat_sales:
        labels = list(cat_sales.keys())
        sizes = list(cat_sales.values())
        colors = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444']
        
        wedges, texts, autotexts = ax2.pie(
            sizes, 
            labels=labels, 
            autopct='%1.1f%%',
            startangle=140, 
            colors=colors[:len(labels)],
            wedgeprops=dict(width=0.4, edgecolor='w', linewidth=2)  # Biểu đồ Donut sang trọng
        )
        
        plt.setp(texts, size=8.5, weight="bold", color="#475569")
        plt.setp(autotexts, size=8.5, weight="bold", color="white")
        ax2.set_title('CƠ CẤU DOANH THU THEO PHÂN LOẠI', fontsize=11, fontweight='bold', color='#1e293b', pad=15)
    else:
        ax2.text(0.5, 0.5, 'Chưa phát sinh doanh thu', 
             horizontalalignment='center', verticalalignment='center',
             fontsize=11, color='#94a3b8', style='italic')
        ax2.set_axis_off()
        
    plt.tight_layout()
    try:
        buf2 = io.BytesIO()
        fig2.savefig(buf2, format='png', bbox_inches='tight')
        buf2.seek(0)
        img2_str = base64.b64encode(buf2.read()).decode('utf-8')
        plt.close(fig2)
        img2_el = document.getElementById("chart-stock-distribution")
        if img2_el:
            img2_el.src = f"data:image/png;base64,{img2_str}"
            img2_el.style.display = "block"
    except Exception as e:
        print("Error saving chart2:", e)

def render_reports():
    net_revenue = 0
    total_cost = 0
    
    for o in store_service.orders:
        if o.is_revenue_generating():
            net_revenue += float(o.value)
            total_cost += float(o.cost_total)
            
    total_loss = 0
    for dp in store_service.deleted_products:
        total_loss += float(dp.cost) * int(dp.quantity)
        
    profit = net_revenue - total_cost
    
    el_rev = document.getElementById("rep-revenue")
    if el_rev: el_rev.innerText = format_currency(net_revenue)
    
    el_cst = document.getElementById("rep-cost")
    if el_cst: el_cst.innerText = format_currency(total_cost)
        
    profit_el = document.getElementById("rep-profit")
    if profit_el:
        profit_el.innerText = format_currency(profit)
        card_border = document.getElementById("profit-card-border")
        if profit >= 0:
            profit_el.style.color = "#3b82f6"
            if card_border: card_border.style.borderLeftColor = "#3b82f6"
        else:
            profit_el.style.color = "#ef4444"
            if card_border: card_border.style.borderLeftColor = "#ef4444"
            
    el_los = document.getElementById("rep-loss")
    if el_los: el_los.innerText = format_currency(total_loss)

    rep_tbody = document.getElementById("report-orders-tbody")
    if rep_tbody:
        count_paid = len([o for o in store_service.orders if o.status == 'paid'])
        count_audit = len([o for o in store_service.orders if o.status == 'kiemtuan'])
        count_pending = len([o for o in store_service.orders if o.status in ['return_pending', 'exchange_pending']])
        count_refund = len([o for o in store_service.orders if o.status == 'refunded'])
        
        val_paid = sum(float(o.value) for o in store_service.orders if o.status == 'paid')
        val_audit = sum(float(o.value) for o in store_service.orders if o.status == 'kiemtuan')
        val_pending = sum(float(o.value) for o in store_service.orders if o.status in ['return_pending', 'exchange_pending'])
        val_refund = sum(float(o.value) for o in store_service.orders if o.status == 'refunded')

        rep_tbody.innerHTML = f"""
            <tr>
              <td style="font-weight:600; color:#10b981;">Đơn Hoàn Tất (Đã thu tiền)</td>
              <td>{count_paid} đơn</td>
              <td style="font-weight:700; color:#10b981;">{format_currency(val_paid)}</td>
              <td>Hàng bán ra trực tiếp bình thường, dòng tiền an toàn.</td>
            </tr>
            <tr>
              <td style="font-weight:600; color:#6366f1;">Đơn Kiểm Kho (Tạm xuất)</td>
              <td>{count_audit} đơn</td>
              <td style="font-weight:700; color:#6366f1;">{format_currency(val_audit)}</td>
              <td>Hàng xuất đi kiểm kê nội bộ / đối tác, chưa chốt doanh số.</td>
            </tr>
            <tr>
              <td style="font-weight:600; color:#f59e0b;">Đơn Chờ Duyệt (Hủy/Đổi)</td>
              <td>{count_pending} đơn</td>
              <td style="font-weight:700; color:#f59e0b;">{format_currency(val_pending)}</td>
              <td>Đang trong trạng thái tranh chấp / chờ quản lý xử lý.</td>
            </tr>
            <tr>
              <td style="font-weight:600; color:#ef4444;">Đơn Hoàn Trả Kho (Thất thu)</td>
              <td>{count_refund} đơn</td>
              <td style="font-weight:700; color:#ef4444;">-{format_currency(val_refund)}</td>
              <td>Giao dịch thất bại, hàng thu hồi nhưng mất chi phí cơ hội.</td>
            </tr>
        """
    is_manager = store_service.current_user.has_manager_privilege() if store_service.current_user else False
    if is_manager:
        try:
            render_dashboard_charts()
        except Exception as e:
            print("Lỗi vẽ biểu đồ:", e)

def get_report_export_data():
    """Lấy dữ liệu để xuất file báo cáo sử dụng OOP properties"""
    rows = [
        ["BÁO CÁO KIỂM KÊ TÀI CHÍNH HỆ THỐNG"],
        [],
        ["Ngày xuất", datetime.now().strftime("%d/%m/%Y %H:%M")],
        [],
        ["Chỉ số", "Giá trị"],
        ["Doanh thu thuần", format_currency(sum(float(o.value) for o in store_service.orders if o.is_revenue_generating()))],
        ["Tổng giá vốn", format_currency(sum(float(o.cost_total) for o in store_service.orders if o.is_revenue_generating()))],
        ["Lợi nhuận thực tế", format_currency(sum(float(o.value) for o in store_service.orders if o.is_revenue_generating()) - sum(float(o.cost_total) for o in store_service.orders if o.is_revenue_generating()))],
        ["Thất thoát / hủy hàng", format_currency(sum(float(dp.cost) * int(dp.quantity) for dp in store_service.deleted_products))],
        [],
        ["Loại đơn", "Số lượng đơn", "Tổng dòng tiền", "Ghi chú"],
        ["Đơn Hoàn Tất", len([o for o in store_service.orders if o.status == 'paid']), format_currency(sum(float(o.value) for o in store_service.orders if o.status == 'paid')), "Hàng bán ra trực tiếp bình thường"],
        ["Đơn Kiểm Kho", len([o for o in store_service.orders if o.status == 'kiemtuan']), format_currency(sum(float(o.value) for o in store_service.orders if o.status == 'kiemtuan')), "Hàng xuất đi kiểm kê nội bộ"],
        ["Đơn Chờ Duyệt", len([o for o in store_service.orders if o.status in ['return_pending', 'exchange_pending']]), format_currency(sum(float(o.value) for o in store_service.orders if o.status in ['return_pending', 'exchange_pending'])), "Đang chờ quản lý xử lý"],
        ["Đơn Hoàn Trả Kho", len([o for o in store_service.orders if o.status == 'refunded']), format_currency(sum(float(o.value) for o in store_service.orders if o.status == 'refunded')), "Giao dịch thất bại"],
        [],
        ["Danh sách chi tiết đơn hàng"],
        ["Thời gian", "Mã đơn", "Chi tiết", "Giá trị", "Trạng thái"]
    ]
    for o in store_service.orders:
        rows.append([
            o.time,
            o.id,
            o.detail,
            format_currency(o.value),
            o.status
        ])
    rows.append([])
    rows.append(["Danh sách hàng đã hủy / thất thoát"])
    rows.append(["Tên sản phẩm", "Giá vốn", "Số lượng", "Giá trị thất thoát"])
    for dp in store_service.deleted_products:
        rows.append([
            dp.name,
            format_currency(dp.cost),
            f"{int(dp.quantity)} cái",
            format_currency(float(dp.cost) * int(dp.quantity))
        ])
    return rows
