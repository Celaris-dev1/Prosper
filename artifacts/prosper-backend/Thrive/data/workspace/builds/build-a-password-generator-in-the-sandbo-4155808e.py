import string
import secrets

def generate_password(length: int) -> str:
    """Generate a random password of the given length."""
    characters = string.ascii_letters + string.digits + string.punctuation
    while True:
        password = ''.join(secrets.choice(characters) for _ in range(length))
        if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)
                and any(c.isdigit() for c in password)
                and any(c in string.punctuation for c in password)):
            break
    return password

def main():
    print("Password Generator")
    print("------------------")
    length = int(input("Enter the desired password length: "))
    if length < 8:
        print("Warning: Password length should be at least 8 characters.")
    password = generate_password(length)
    print(f"Generated Password : {password}")

if __name__ == "__main__":
    main()
