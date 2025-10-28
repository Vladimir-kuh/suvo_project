from py_vapid import Vapid

def generate_keys():
    vapid = Vapid()
    vapid_keys = vapid.generate_keys()
    private_key = vapid_keys.private_key
    public_key = vapid_keys.public_key
    
    print("VAPID_PUBLIC_KEY:")
    print(public_key)
    print("\nVAPID_PRIVATE_KEY:")
    print(private_key)
    print("\n# Добавьте эти ключи в ваш settings.py")

if __name__ == "__main__":
    generate_keys()