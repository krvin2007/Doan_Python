from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class Product:
    name: str
    cost: float
    price: float
    quantity: int
    barcode: str = ""

    def get_profit(self) -> float:
        return self.price - self.cost

    def update_stock(self, delta: int):
        self.quantity = int(self.quantity) + int(delta)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "cost": self.cost,
            "price": self.price,
            "quantity": self.quantity,
            "barcode": self.barcode,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]):
        return cls(
            name=d.get('name', ''),
            cost=float(d.get('cost', 0)),
            price=float(d.get('price', 0)),
            quantity=int(d.get('quantity', 0)),
            barcode=d.get('barcode', '') or "",
        )

@dataclass
class User:
    username: str
    pin: str
    role: str
    display_name: str

    def check_pin(self, maybe_pin: str) -> bool:
        return str(self.pin) == str(maybe_pin)

    def has_manager_privilege(self) -> bool:
        return self.role == 'manager'

    def to_dict(self) -> Dict[str, Any]:
        return {
            'username': self.username,
            'pin': self.pin,
            'role': self.role,
            'display_name': self.display_name,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]):
        return cls(
            username=d.get('username', ''),
            pin=str(d.get('pin', '')),
            role=d.get('role', 'staff'),
            display_name=d.get('display_name', d.get('username', '')),
        )

@dataclass
class CartItem:
    name: str
    cost: float
    price: float
    quantity: int
    barcode: str = ""

    def to_dict(self):
        return {
            'name': self.name,
            'cost': self.cost,
            'price': self.price,
            'quantity': self.quantity,
            'barcode': self.barcode,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]):
        return cls(
            name=d.get('name', ''),
            cost=float(d.get('cost', 0)),
            price=float(d.get('price', 0)),
            quantity=int(d.get('quantity', 0)),
            barcode=d.get('barcode', '') or "",
        )

@dataclass
class Order:
    id: str
    time: str
    detail: str
    value: float
    status: str
    items: List[CartItem] = field(default_factory=list)
    cost_total: float = 0.0

    def is_completed(self) -> bool:
        return self.status == 'paid'

    def is_revenue_generating(self) -> bool:
        return self.status in ['paid', 'kiemtuan']

    def get_profit(self) -> float:
        return self.value - self.cost_total

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'time': self.time,
            'detail': self.detail,
            'value': self.value,
            'status': self.status,
            'cost_total': self.cost_total,
            'items': [it.to_dict() for it in self.items],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]):
        items = [CartItem.from_dict(it) for it in d.get('items', [])]
        return cls(
            id=d.get('id', ''),
            time=d.get('time', ''),
            detail=d.get('detail', ''),
            value=float(d.get('value', 0)),
            status=d.get('status', ''),
            items=items,
            cost_total=float(d.get('cost_total', d.get('cost_total', 0)))
        )
