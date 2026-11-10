from getpass import getpass
from credential_utils import set_api_key
from cdd_client import get_projects
from config import VAULT_ID

def main():
    username = input("Username: ")
    api_key = getpass("CDD API key: ")
    # api_key = input("CDD API key: ")

    try:
        get_projects(api_key=api_key, vault_id=VAULT_ID)
    except Exception as e:
        print(f"Verification FAILED for {username}: {e}")
        print("Nothing was stored.  Check the API key for typos and try again.")
        return

    set_api_key(username=username, api_key=api_key)
    print(f"Verified and stored credentials for {username}.")

if __name__ == "__main__":
    main()