# backend/security.py - Password la secret encrypted code (hash) madhe badalnari file

import hashlib
import hmac
import secrets


# Function 1: Register kartana sadha password -> secret hash madhe convert kar
def hash_password(plain_password: str) -> str:
    # Step 1: Ek random secret code (salt) tayar kar (darveles vegla asto)
    salt = secrets.token_hex(16)

    # Step 2: Password + salt la 1,00,000 veles mix karun scrambled code banav
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000
    ).hex()

    # Step 3: Salt aani hash donhi "$" ne jodun database madhe save karnyasathi de
    return f"{salt}${hashed}"


# Function 2: Login kartana user ne taklela password khara ahe ka check kar
def verify_password(plain_password: str, stored_hash: str) -> bool:
    try:
        # Step 1: Database madhun aalela "salt$hash" don tukdyat tod
        salt, original_hash = stored_hash.split("$")

        # Step 2: User ne aata taklela password tech salt vaprun parat mix kar
        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            100_000
        ).hex()

        # Step 3: Donhi hash exact same ahet ka safe padhatine check kar (True/False)
        return hmac.compare_digest(original_hash, new_hash)
    except ValueError:
        return False