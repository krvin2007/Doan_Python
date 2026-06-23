from datetime import datetime
import json
import random
from typing import List, Optional
from pyscript import window
from models import Product, User, Order, CartItem

class StoreService:
    def __init__(self):
        self.products: List[Product] = []
        self.orders: List[Order] = []
        self.deleted_products: List[Product] = []
        self.cart: List[CartItem] = []
        self.current_user: Optional[User] = None

    def initialize_db(self):
        db_ver = window.localStorage.getItem('pyscript_db_version')
        if db_ver != 'v5':
            window.localStorage.removeItem('pyscript_products_db')
            window.localStorage.removeItem('pyscript_orders_db')
            window.localStorage.removeItem('pyscript_deleted_db')
            window.localStorage.removeItem('pyscript_cart')
            window.localStorage.setItem('pyscript_db_version', 'v5')

    def load_all_data(self):
        self.initialize_db()
        
        # Load orders
        try:
            orders_data = window.localStorage.getItem('pyscript_orders_db')
            raw_orders = json.loads(orders_data) if orders_data else []
            self.orders.clear()
            self.orders.extend([Order.from_dict(o) for o in raw_orders])
        except Exception as e:
            print("Lỗi load đơn hàng:", e)
            self.orders.clear()

        # Load cart
        try:
            cart_data = window.localStorage.getItem('pyscript_cart')
            raw_cart = json.loads(cart_data) if cart_data else []
            self.cart.clear()
            self.cart.extend([CartItem.from_dict(it) for it in raw_cart])
        except Exception as e:
            print("Lỗi load giỏ hàng:", e)
            self.cart.clear()
        
        # Load deleted products
        try:
            deleted_data = window.localStorage.getItem('pyscript_deleted_db')
            raw_deleted = json.loads(deleted_data) if deleted_data else []
            self.deleted_products.clear()
            self.deleted_products.extend([Product.from_dict(p) for p in raw_deleted])
        except Exception as e:
            print("Lỗi load hàng hủy:", e)
            self.deleted_products.clear()
        
        # Load products
        try:
            data = window.localStorage.getItem('pyscript_products_db')
            if data:
                raw_products = json.loads(data)
                self.products.clear()
                for p in raw_products:
                    if 'cost' not in p:
                        try:
                            p['cost'] = int(float(p.get('price', 0)) * 0.7)
                        except:
                            p['cost'] = 0
                    if 'barcode' not in p:
                        p['barcode'] = ""
                    self.products.append(Product.from_dict(p))
            else:
                self.products.clear()
                self.save_products()
        except Exception as e:
            print("Lỗi load sản phẩm:", e)
            self.products.clear()

    def save_products(self):
        window.localStorage.setItem('pyscript_products_db', json.dumps([p.to_dict() for p in self.products]))

    def save_orders(self):
        window.localStorage.setItem('pyscript_orders_db', json.dumps([o.to_dict() for o in self.orders]))

    def save_deleted(self):
        window.localStorage.setItem('pyscript_deleted_db', json.dumps([p.to_dict() for p in self.deleted_products]))

    def save_cart(self):
        window.localStorage.setItem('pyscript_cart', json.dumps([it.to_dict() for it in self.cart]))

    # --- User operations ---
    def get_accounts(self) -> List[User]:
        try:
            data = window.localStorage.getItem('pyscript_accounts_db')
            if data:
                return [User.from_dict(acc) for acc in json.loads(data)]
        except:
            pass
        default_accounts = [
            {"username": "admin", "pin": "1234", "role": "manager", "display_name": "Quản Lý"},
            {"username": "staff", "pin": "0000", "role": "staff", "display_name": "Nhân Viên"}
        ]
        window.localStorage.setItem('pyscript_accounts_db', json.dumps(default_accounts))
        return [User.from_dict(acc) for acc in default_accounts]

    def authenticate(self, username: str, pin: str) -> Optional[User]:
        accounts = self.get_accounts()
        for acc in accounts:
            if acc.username == username.lower() and acc.check_pin(pin):
                self.current_user = acc
                return acc
        return None

    def logout(self):
        self.current_user = None

    def update_account_pin(self, username: str, new_pin: str) -> List[User]:
        accounts = self.get_accounts()
        updated = False
        for acc in accounts:
            if acc.username == username:
                acc.pin = new_pin
                updated = True
                break
        if not updated:
            accounts.append(User(username=username, pin=new_pin, role='staff', display_name='Nhân Viên'))
        window.localStorage.setItem('pyscript_accounts_db', json.dumps([a.to_dict() for a in accounts]))
        return accounts

    # --- Product operations ---
    def add_product(self, name: str, cost: float, price: float, quantity: int, barcode: str) -> Product:
        new_prod = Product(name=name, cost=cost, price=price, quantity=quantity, barcode=barcode)
        self.products.append(new_prod)
        self.save_products()
        return new_prod

    def check_barcode_exists(self, barcode: str) -> Optional[Product]:
        if not barcode:
            return None
        for p in self.products:
            if p.barcode == barcode:
                return p
        return None

    def import_stock(self, index: int, qty: int):
        self.products[index].update_stock(qty)
        self.save_products()

    def export_stock(self, index: int, qty: int) -> Order:
        p = self.products[index]
        p.update_stock(-qty)
        self.save_products()
        
        oid = f"DH{random.randint(100, 999)}"
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
        val_total = float(p.price) * qty
        cost_total = float(p.cost) * qty
        
        new_order = Order(
            id=oid,
            time=now_str,
            detail=f"Xuất bán hàng: {p.name} (SL: {qty})",
            value=val_total,
            cost_total=cost_total,
            status="paid",
            items=[CartItem(name=p.name, cost=p.cost, price=p.price, quantity=qty, barcode=p.barcode)]
        )
        self.orders.append(new_order)
        self.save_orders()
        return new_order

    def delete_stock(self, index: int, qty: int):
        p = self.products[index]
        if qty == p.quantity:
            deleted_p = self.products.pop(index)
            deleted_p.quantity = qty
            self.deleted_products.append(deleted_p)
        else:
            p.update_stock(-qty)
            deleted_p = Product(
                name=p.name,
                cost=p.cost,
                price=p.price,
                quantity=qty,
                barcode=p.barcode
            )
            self.deleted_products.append(deleted_p)
        self.save_products()
        self.save_deleted()

    # --- Cart operations ---
    def add_to_cart(self, index: int) -> Optional[str]:
        p = self.products[index]
        if p.quantity <= 0:
            return "out_of_stock"
            
        item_in_cart = None
        for item in self.cart:
            if item.name == p.name:
                item_in_cart = item
                break
                
        current_cart_qty = item_in_cart.quantity if item_in_cart else 0
        if current_cart_qty + 1 > p.quantity:
            return "limit_exceeded"
            
        if item_in_cart:
            item_in_cart.quantity = current_cart_qty + 1
        else:
            self.cart.append(CartItem(
                name=p.name,
                cost=p.cost,
                price=p.price,
                quantity=1,
                barcode=p.barcode
            ))
        self.save_cart()
        return "success"

    def change_cart_qty(self, index: int, diff: int) -> Optional[str]:
        item = self.cart[index]
        p = None
        for prod in self.products:
            if prod.name == item.name:
                p = prod
                break
        if not p:
            return "product_not_found"
            
        new_qty = item.quantity + diff
        if new_qty <= 0:
            self.cart.pop(index)
            self.save_cart()
            return "removed"
        elif new_qty > p.quantity:
            return "limit_exceeded"
        else:
            item.quantity = new_qty
            self.save_cart()
            return "updated"

    def remove_from_cart(self, index: int) -> str:
        item = self.cart.pop(index)
        self.save_cart()
        return item.name

    def clear_cart(self):
        self.cart.clear()
        self.save_cart()

    def checkout_cart(self, checkout_status: str, note: str) -> Optional[Order]:
        if not self.cart:
            return None
            
        # Deduct stock
        for item in self.cart:
            for p in self.products:
                if p.name == item.name:
                    p.update_stock(-item.quantity)
                    break
                    
        # Create Combined Order
        oid = f"DH{random.randint(100, 999)}"
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
        
        details_list = []
        total_val = 0
        total_cost = 0
        for item in self.cart:
            qty = item.quantity
            details_list.append(f"{item.name} (SL: {qty})")
            total_val += float(item.price) * qty
            total_cost += float(item.cost) * qty

        details_str = "Xuất bán hàng giỏ hàng: " + "; ".join(details_list)
        if note:
            details_str += f" | Ghi chú: {note}"

        new_order = Order(
            id=oid,
            time=now_str,
            detail=details_str,
            value=total_val,
            cost_total=total_cost,
            status=checkout_status,
            items=[CartItem(name=it.name, cost=it.cost, price=it.price, quantity=it.quantity, barcode=it.barcode) for it in self.cart]
        )
        self.orders.append(new_order)
        self.cart.clear()
        
        self.save_cart()
        self.save_products()
        self.save_orders()
        return new_order

    # --- Order actions ---
    def submit_cancel_request(self, oid: str, reason: str):
        for o in self.orders:
            if o.id == oid:
                o.status = "return_pending"
                o.detail = f"{o.detail} | Lý do hủy: {reason}"
                break
        self.save_orders()

    def submit_exchange_request(self, oid: str, reason: str):
        for o in self.orders:
            if o.id == oid:
                o.status = "exchange_pending"
                o.detail = f"{o.detail} | Lý do đổi: {reason}"
                break
        self.save_orders()

    def approve_refund(self, oid: str):
        for o in self.orders:
            if o.id == oid:
                o.status = "refunded"
                break
        self.save_orders()

    def approve_exchange(self, oid: str):
        for o in self.orders:
            if o.id == oid:
                o.status = "paid"
                o.detail = f"{o.detail} (Đã đổi xong)"
                break
        self.save_orders()
