
import re
from typing import Final


class PasswordStrengthEstimator:

    LOWERCASE: Final = re.compile(r'[a-z]')
    UPPERCASE: Final = re.compile(r'[A-Z]')
    DIGITS: Final = re.compile(r'\d')
    SPECIAL: Final = re.compile(r'[^a-zA-Z0-9]')


    SEQUENTIAL: Final = re.compile(
        r'(?:0123456789|1234567890|'
        r'abcdefghijklmnopqrstuvwxyz|'
        r'qwertyuiop|asdfghjkl|zxcvbnm)',
        re.IGNORECASE
    )

    REPETITION: Final = re.compile(r'(.)\1{2,}')

    COMMON_PATTERNS: Final = re.compile(
        r'password|qwerty|admin|letmein|'
        r'welcome|iloveyou|123456|111111',
        re.IGNORECASE
    )

    @classmethod
    def estimate(cls, password: str) -> dict:
        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")

        score = 0
        feedback = []

        length = len(password)


        if length >= 60:
            score += 60
        elif length >= 40:
            score += 55
        elif length >= 20:
            score += 40
        elif length >= 16:
            score += 35
        elif length >= 12:
            score += 25
        elif length >= 8:
            score += 15
        else:
            feedback.append("Password is too short.")


        classes = {
            "lowercase": bool(cls.LOWERCASE.search(password)),
            "uppercase": bool(cls.UPPERCASE.search(password)),
            "digits": bool(cls.DIGITS.search(password)),
            "special": bool(cls.SPECIAL.search(password))
        }

        diversity = sum(classes.values())
        score += diversity * 10

        if diversity < 3:
            feedback.append(
                "Use a wider variety of character types."
            )


        if cls.SEQUENTIAL.search(password):
            score -= 15
            feedback.append(
                "Avoid predictable character sequences."
            )


        if cls.REPETITION.search(password):
            score -= 10
            feedback.append(
                "Avoid long repetitions of the same character."
            )


        if cls.COMMON_PATTERNS.search(password):
            score -= 30
            feedback.append(
                "Password contains a commonly used pattern."
            )


        score = max(0, min(score, 100))

        if score >= 80:
            strength = "Very strong"
        elif score >= 60:
            strength = "Strong"
        elif score >= 40:
            strength = "Moderate"
        elif score >= 20:
            strength = "Weak"
        else:
            strength = "Very weak"

        if not feedback:
            feedback.append("No obvious weaknesses detected.")

        return {
            "score": score,
            "strength": strength,
            "length": length,
            "character_classes": classes,
            "feedback": feedback
        }
