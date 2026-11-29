from typing import Optional, Tuple
import os
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
import base64


def hash(password: str, salt: Optional[bytes] = None) -> Tuple[str, str]:

    if salt is None:
        salt = os.urandom(16)

    kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
    hash = kdf.derive(password.encode("utf-8"))
    return (hash.hex(), salt.hex())
