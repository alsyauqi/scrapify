"""
Helper script to load credentials from file
"""


def load_credentials(filepath="credentials.txt"):
    """Load username and password from credentials file"""
    credentials = {}

    try:
        with open(filepath, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    if "=" in line:
                        key, value = line.split("=", 1)
                        credentials[key.strip()] = value.strip()

        return credentials.get("username"), credentials.get("password")

    except FileNotFoundError:
        print(f"❌ Credentials file not found: {filepath}")
        print(f"   Create it from credentials.example.txt")
        return None, None
    except Exception as e:
        print(f"❌ Error loading credentials: {e}")
        return None, None


if __name__ == "__main__":
    # Test credential loading
    username, password = load_credentials()
    if username and password:
        print(f"✅ Loaded credentials for user: {username}")
    else:
        print("❌ Failed to load credentials")
