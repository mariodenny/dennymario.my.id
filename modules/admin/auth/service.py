from collections import defaultdict
import re
import time

from modules.admin.auth.model import Admin
from modules.admin.auth.repository import AdminRepository

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,80}$")


class AuthError(Exception):
    """Base authentication error."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AuthThrottledError(AuthError):
    """Raised when login attempts exceed allowed rate limit."""

    def __init__(self, retry_after: int) -> None:
        minutes = max(1, (retry_after + 59) // 60)
        super().__init__(
            f"Too many failed login attempts. Please try again in {minutes} minute(s).",
            status_code=429,
        )
        self.retry_after = retry_after


class AuthService:
    """Business logic for admin authentication and CLI admin provisioning."""

    def __init__(self, repository: AdminRepository) -> None:
        self._repository = repository
        self._failed_attempts: dict[str, list[float]] = defaultdict(list)

    def get_admin_by_id(self, admin_id: int) -> Admin | None:
        return self._repository.get_by_id(admin_id)

    def reset_throttle(self, client_key: str | None = None) -> None:
        if client_key is None:
            self._failed_attempts.clear()
        else:
            self._failed_attempts.pop(client_key, None)

    def _prune_attempts(self, client_key: str, lockout_seconds: int) -> list[float]:
        now = time.monotonic()
        recent = [
            ts for ts in self._failed_attempts.get(client_key, [])
            if (now - ts) < lockout_seconds
        ]
        if recent:
            self._failed_attempts[client_key] = recent
        else:
            self._failed_attempts.pop(client_key, None)
        return recent

    def _check_throttle(
        self, client_key: str, max_attempts: int, lockout_seconds: int
    ) -> None:
        recent = self._prune_attempts(client_key, lockout_seconds)
        if len(recent) >= max_attempts:
            oldest = recent[0]
            retry_after = max(1, int(lockout_seconds - (time.monotonic() - oldest)))
            raise AuthThrottledError(retry_after=retry_after)

    def _record_failure(self, client_key: str) -> None:
        self._failed_attempts[client_key].append(time.monotonic())

    def authenticate(
        self,
        identifier: str,
        password: str,
        client_key: str,
        max_attempts: int = 5,
        lockout_seconds: int = 900,
    ) -> Admin:
        self._check_throttle(client_key, max_attempts, lockout_seconds)

        cleaned_identifier = (identifier or "").strip()
        if not cleaned_identifier or not password:
            raise AuthError("Username/email and password are required.", status_code=400)

        admin = self._repository.get_by_identifier(cleaned_identifier)
        if admin is None or not admin.check_password(password):
            self._record_failure(client_key)
            raise AuthError("Invalid username/email or password.", status_code=401)

        self.reset_throttle(client_key)
        return self._repository.update_last_login(admin)

    def create_admin(
        self,
        username: str,
        email: str,
        password: str,
        password_confirm: str,
    ) -> Admin:
        cleaned_username = (username or "").strip()
        cleaned_email = (email or "").strip().lower()

        if not USERNAME_RE.match(cleaned_username):
            raise AuthError(
                "Username must be 3–80 characters and contain only letters, numbers, '.', '_', or '-'."
            )
        if not EMAIL_RE.match(cleaned_email):
            raise AuthError("Please enter a valid email address.")
        if not password or len(password) < 8:
            raise AuthError("Password must be at least 8 characters long.")
        if password != password_confirm:
            raise AuthError("Password confirmation does not match.")

        if self._repository.get_by_username(cleaned_username):
            raise AuthError("An admin account with that username already exists.")
        if self._repository.get_by_email(cleaned_email):
            raise AuthError("An admin account with that email already exists.")

        admin = Admin(username=cleaned_username, email=cleaned_email)
        admin.set_password(password)
        return self._repository.create(admin)
