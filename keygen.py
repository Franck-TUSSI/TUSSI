"""
TUSSI - Gestionnaire de clés et licences
=========================================
Compatible Python 3.8+

La clé est un mélange de : clé_IA (20 consonnes, 70% majuscules) + date limite
La date est injectée dans la clé à des positions fixes.
"""

import os
import sys
import random
import string
from datetime import datetime

CONSONANTS       = "BCDFGHJKLMNPQRSTVWXYZ"
CONSONANTS_LOWER = CONSONANTS.lower()


def generate_ai_key(length=20):
    # type: (int) -> str
    """Génère la clé IA : 20 consonnes, 70% majuscules."""
    n_upper = int(length * 0.7)
    n_lower = length - n_upper
    chars = (
        random.choices(CONSONANTS, k=n_upper) +
        random.choices(CONSONANTS_LOWER, k=n_lower)
    )
    random.shuffle(chars)
    return "".join(chars)


def encode_license(ai_key, expiry_date):
    # type: (str, str) -> str
    """
    Encode la licence en injectant les caractères de la date dans la clé.
    Format date : aaaa/mm/jj
    """
    try:
        datetime.strptime(expiry_date, "%Y/%m/%d")
    except ValueError:
        raise ValueError("Format date invalide. Utiliser : aaaa/mm/jj")

    date_chars = list(expiry_date)  # 10 caractères
    DATE_POSITIONS = [1, 4, 7, 10, 13, 16, 19, 22, 25, 28]

    final = list(ai_key)
    for i, pos in enumerate(DATE_POSITIONS):
        final.insert(pos, date_chars[i])

    import base64
    raw   = "".join(final)
    SEL   = 42
    xored = bytes([ord(c) ^ SEL for c in raw])
    return base64.b64encode(xored).decode("utf-8")


def decode_license(encoded):
    # type: (str) -> tuple
    """Décode la licence. Retourne ("", "") si invalide."""
    import base64
    try:
        SEL   = 42
        xored = base64.b64decode(encoded.encode("utf-8"))
        raw   = "".join([chr(b ^ SEL) for b in xored])

        DATE_POSITIONS = [1, 4, 7, 10, 13, 16, 19, 22, 25, 28]
        date_chars, key_chars = [], []
        for i, c in enumerate(raw):
            if i in DATE_POSITIONS:
                date_chars.append(c)
            else:
                key_chars.append(c)

        ai_key      = "".join(key_chars)
        expiry_date = "".join(date_chars)
        datetime.strptime(expiry_date, "%Y/%m/%d")
        return ai_key, expiry_date
    except Exception:
        return "", ""


def is_license_valid():
    # type: () -> bool
    """Vérifie si la licence est valide et non expirée."""
    key_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "license.key")
    if not os.path.exists(key_file):
        return False
    with open(key_file, "r") as f:
        encoded = f.read().strip()
    ai_key, expiry_date = decode_license(encoded)
    if not ai_key or not expiry_date:
        return False
    expiry = datetime.strptime(expiry_date, "%Y/%m/%d")
    return datetime.now() <= expiry


def get_expiry_date():
    # type: () -> str
    """Retourne la date d'expiration de la licence."""
    key_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "license.key")
    if not os.path.exists(key_file):
        return "Aucune licence"
    with open(key_file, "r") as f:
        encoded = f.read().strip()
    _, expiry_date = decode_license(encoded)
    return expiry_date or "Licence invalide"


def create_license(expiry_date, output_path=None):
    # type: (str, object) -> tuple
    """
    Crée un fichier de licence.
    Args:
        expiry_date : Date au format aaaa/mm/jj
        output_path : Chemin du fichier (défaut : .c/license.key)
    """
    ai_key  = generate_ai_key()
    encoded = encode_license(ai_key, expiry_date)

    if output_path is None:
        output_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "license.key"
        )

    with open(str(output_path), "w") as f:
        f.write(encoded)

    print("  Licence creee avec succes !")
    print("  Cle IA     : {}".format(ai_key))
    print("  Expiration : {}".format(expiry_date))
    print("  Fichier    : {}".format(output_path))
    return ai_key, encoded


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python keygen.py <date>")
        print("Exemple: python keygen.py 2027/12/31")
        sys.exit(1)
    create_license(sys.argv[1])
