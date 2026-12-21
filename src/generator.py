import secrets
import string
from typing import Final


class Generator:
    MIN_LENGTH: Final = 12
    MAX_LENGTH: Final = 128
    LOWERCASE: Final = string.ascii_lowercase
    UPPERCASE: Final = string.ascii_uppercase
    DIGITS: Final = string.digits
    SPECIAL_CHARS: Final = "!@#$%^&*()-_=+[]{}:,.?"
    ALPHABET = string.ascii_uppercase + string.ascii_lowercase + string.digits + SPECIAL_CHARS

    @classmethod
    def generate(cls, length: int = 20, lowercase: bool = False, uppercase: bool = False, digits: bool = True, special_chars: bool = True):
        if not cls.MIN_LENGTH <= length <= cls.MAX_LENGTH:
            raise ValueError(
                f"Length must be between "
                f"{cls.MIN_LENGTH} and {cls.MAX_LENGTH}."
            )
        groups = []
        if lowercase:
            groups.append(cls.LOWERCASE)
        if uppercase:
            groups.append(cls.UPPERCASE)
        if digits:
            groups.append(cls.DIGITS)
        if special_chars:
            groups.append(cls.SPECIAL_CHARS)
        if not groups:
            raise ValueError("At least one character set is required.")

        if length < len(groups):
            raise ValueError(
                "Length must accommodate every selected character set."
            )
        alphabet = "".join(groups)

        password  = [secrets.choice(group) for group in groups]
        password.extend(secrets.choice(alphabet) for _ in range(length -len(password)))
        secrets.SystemRandom().shuffle(password)
        return "".join(password)
