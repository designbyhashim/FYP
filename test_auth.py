
from auth import register_user, login_user

success, message = register_user(
    "Test Student",
    "student@example.com",
    "student123",
    "student"
)

print("Registration:", message)

user = login_user("student@example.com", "student123")

if user:
    print("Login successful!")
    print("User:", user)
else:
    print("Login failed!")
