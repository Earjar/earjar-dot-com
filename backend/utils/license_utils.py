import secrets

# no 0/O or 1/I/L, so keys read back correctly when typed from an email
_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"

def generate_license_key(prefix: str = "STOG", groups: int = 4, group_size: int = 4) -> str:
    """e.g. STOG-7K2P-9QXM-4HDA-W3RT"""
    parts = ["".join(secrets.choice(_ALPHABET) for _ in range(group_size)) for _ in range(groups)]
    return "-".join([prefix, *parts])
