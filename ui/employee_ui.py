from pyscript import window, document
from state import store_service
from models import User
from auth import get_accounts

def update_account_pin(username, new_pin):
    """Cập nhật hoặc tạo mã PIN cho tài khoản nhân viên thông qua StoreService"""
    return store_service.update_account_pin(username, new_pin)

def open_pin_modal():
    """Mở modal quản lý PIN nhân viên cho quản lý"""
    accounts = get_accounts()
    select_el = document.getElementById('pin-account-select')
    error_el = document.getElementById('pin-error-msg')
    if not select_el:
        return

    staff_accounts = [acc for acc in accounts if acc.role == 'staff']
    if not staff_accounts:
        staff_accounts = [User(username='staff', pin='0000', role='staff', display_name='Nhân Viên')]

    select_el.innerHTML = ""
    for acc in staff_accounts:
        option = document.createElement('option')
        option.value = acc.username
        option.innerText = acc.username
        select_el.appendChild(option)

    if error_el:
        error_el.innerText = ""
    pin_input = document.getElementById('pin-account-value')
    if pin_input:
        pin_input.value = ""

    document.getElementById('modal-manage-pin').classList.add('open')

def save_pin_changes(e):
    select_el = document.getElementById('pin-account-select')
    pin_input = document.getElementById('pin-account-value')
    error_el = document.getElementById('pin-error-msg')
    if not select_el or not pin_input or not error_el:
        return

    username = select_el.value.strip()
    new_pin = pin_input.value.strip()
    if not username or not new_pin:
        error_el.innerText = '⚠ Vui lòng nhập mã PIN mới cho nhân viên.'
        return
    if len(new_pin) < 4:
        error_el.innerText = '⚠ Mã PIN phải ít nhất 4 ký tự.'
        return

    update_account_pin(username, new_pin)
    error_el.innerText = ''
    if document.getElementById('modal-manage-pin'):
        document.getElementById('modal-manage-pin').classList.remove('open')
    window.showNotification(f"Đã cập nhật mã PIN cho {username}.")
