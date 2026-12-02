#main script to import chemicals

from config import *
from credential_utils import get_api_key
from file_discovery import discover_user_files
from sdf_processor import process_sdf

def main():

    EMAIL_DOMAIN = os.environ.get("EMAIL_DOMAIN")

    #log file separator for start of run
    logger.info("\n")
    logger.info("=" * 60)
    logger.info("CDD Import run started")
    logger.info("=" * 60)

    user_files = discover_user_files(shared_folder=SHARED_FOLDER)

    for username, sdf_files in user_files.items():
        api_key = get_api_key(username=username)
        if api_key is None:
            logger.error(f"Skipping {username}: no stored credentials found")
            continue

        user_email=f"{username}{EMAIL_DOMAIN}"
        logger.info(f"Processing files for {username} ({user_email})")

        for sdf in sdf_files:
            process_sdf(sdf_path=sdf, api_key=api_key, vault_id=VAULT_ID, user_email=user_email)

        # log file separator after all files for current user are done
        logger.info(f"Completed processing for {username}")
        logger.info("-" * 60)

    #log file separator after all users complete
    logger.info("=" * 60)
    logger.info("Completed processing for all users!")
    logger.info("=" * 60)
    logger.info("\n")

if __name__ == "__main__":
    main()