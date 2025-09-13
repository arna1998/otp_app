"""
Golang OTP Auth API - Python Version (Complete Presentation)

این فایل شامل:
1. تولید OTP و چاپ در کنسول
2. ورود/ثبت‌نام با OTP و JWT Mock
3. مدیریت کاربران (لیست، جستجو، دریافت جزئیات)
4. Rate Limiting (حداکثر ۳ درخواست OTP در ۱۰ دقیقه)
5. CLI تعاملی برای تست بدون سرور
6. مستندات Swagger-like و نمونه درخواست/پاسخ

Endpoints Documentation (Swagger-like):

POST /auth/request-otp
- توضیح: تولید OTP و چاپ در کنسول
- Body: {"phone": "09123456789"}
- پاسخ 200: {"message": "OTP تولید شد و در کنسول چاپ شد"}
- پاسخ 429: {"error": "حداکثر ۳ درخواست OTP در ۱۰ دقیقه مجاز است"}

POST /auth/verify-otp
- توضیح: ورود/ثبت‌نام با OTP و بازگرداندن JWT Token
- Body: {"phone": "09123456789", "otp": "123456"}
- پاسخ 200: {"user": {...}, "token": "..."}
- پاسخ 401: {"error": "OTP نامعتبر یا منقضی شده"}

GET /users
- توضیح: لیست کاربران با صفحه‌بندی و جستجو
- Query Params: page, limit, search
- پاسخ 200: [{"id": 1, "phone_number": "...", "registration_at": "..."}]

GET /users/{id}
- توضیح: دریافت جزئیات یک کاربر
- پاسخ 200: {"id": 1, "phone_number": "...", "registration_at": "..."}
- پاسخ 404: {"error": "کاربر یافت نشد"}
"""

import time
import random
from datetime import datetime


# Models
class User:
    _id_counter = 1
    def __init__(self, phone):
        self.id = User._id_counter
        User._id_counter += 1
        self.phone_number = phone
        self.registration_at = datetime.now()


# In-Memory Storage
users = []
otp_store = {}
otp_requests = {}


# OTP Functions
def generate_otp():
    return f"{random.randint(0, 999999):06d}"

def create_otp(phone):
    now = time.time()
    requests = otp_requests.get(phone, [])
    requests = [t for t in requests if now - t <= 600]  
    if len(requests) >= 3:
        return None, "حداکثر ۳ درخواست OTP در ۱۰ دقیقه مجاز است"
    requests.append(now)
    otp_requests[phone] = requests

    code = generate_otp()
    otp_store[phone] = {"code": code, "expires_at": now + 120}  
    print(f"[Console] OTP for {phone}: {code}")  
    return code, None

def verify_otp(phone, code):
    otp = otp_store.get(phone)
    if not otp or otp["code"] != code or time.time() > otp["expires_at"]:
        return False
    del otp_store[phone]
    return True


# JWT Mock
def generate_jwt(user_id):
    return f"mock-jwt-token-for-user-{user_id}"


# User Service
def get_user_by_phone(phone):
    for u in users:
        if u.phone_number == phone:
            return u
    return None

def create_user(phone):
    u = User(phone)
    users.append(u)
    return u

def get_user_by_id(user_id):
    for u in users:
        if u.id == user_id:
            return u
    return None

def list_users(search=None, page=1, limit=10):
    filtered = users
    if search:
        filtered = [u for u in users if search in u.phone_number]
    start = (page - 1) * limit
    end = start + limit
    return filtered[start:end]


# Handlers (Simulating REST API)
def request_otp_handler(phone):
    """POST /auth/request-otp"""
    code, err = create_otp(phone)
    if err:
        return {"error": err}, 429
    return {"message": "OTP تولید شد و در کنسول چاپ شد"}, 200

def verify_otp_handler(phone, code):
    """POST /auth/verify-otp"""
    if not verify_otp(phone, code):
        return {"error": "OTP نامعتبر یا منقضی شده"}, 401

    user = get_user_by_phone(phone)
    if not user:
        user = create_user(phone)

    token = generate_jwt(user.id)
    return {"user": {"id": user.id, "phone_number": user.phone_number,
                     "registration_at": str(user.registration_at)},
            "token": token}, 200

def get_user_handler(user_id):
    """GET /users/{id}"""
    user = get_user_by_id(user_id)
    if not user:
        return {"error": "کاربر یافت نشد"}, 404
    return {"id": user.id, "phone_number": user.phone_number,
            "registration_at": str(user.registration_at)}, 200

def list_users_handler(search=None, page=1, limit=10):
    """GET /users"""
    result = list_users(search, page, limit)
    return [{"id": u.id, "phone_number": u.phone_number, "registration_at": str(u.registration_at)}
            for u in result], 200


# Interactive CLI (Postman-like)
def main_menu():
    while True:
        print("\n=== OTP Auth CLI Menu ===")
        print("1. درخواست OTP")
        print("2. ورود/ثبت‌نام با OTP")
        print("3. لیست کاربران")
        print("4. جزئیات یک کاربر")
        print("5. خروج")

        choice = input("انتخاب شما: ")
        if choice == "1":
            phone = input("شماره تلفن: ")
            res, status = create_otp(phone)
            if status:
                print(res)
            else:
                print("[OK]", res)
        elif choice == "2":
            phone = input("شماره تلفن: ")
            code = input("OTP: ")
            if not verify_otp(phone, code):
                print("OTP نامعتبر یا منقضی شده")
            else:
                user_obj = get_user_by_phone(phone)
                if not user_obj:
                    user_obj = create_user(phone)
                token = generate_jwt(user_obj.id)
                print(f"ورود موفق! JWT Token: {token}")
        elif choice == "3":
            search = input("جستجو (اختیاری): ")
            page = int(input("صفحه: ") or 1)
            limit = int(input("تعداد در هر صفحه: ") or 10)
            result = list_users(search, page, limit)
            for u in result:
                print(f"ID:{u.id}, Phone:{u.phone_number}, Registered:{u.registration_at}")
        elif choice == "4":
            uid = int(input("ID کاربر: "))
            u = get_user_by_id(uid)
            if u:
                print(f"ID:{u.id}, Phone:{u.phone_number}, Registered:{u.registration_at}")
            else:
                print("کاربر یافت نشد")
        elif choice == "5":
            print("خروج...")
            break
        else:
            print("انتخاب نامعتبر!")

if __name__ == "__main__":
    main_menu()
