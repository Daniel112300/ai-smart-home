from werkzeug.security import check_password_hash, generate_password_hash


class AuthError(Exception):
    pass


class AuthService:
    MIN_PASSWORD_LENGTH = 4
    MAX_PASSWORD_LENGTH = 128

    def __init__(self, repository):
        self.repository = repository

    def is_configured(self):
        return bool(self.repository.get_auth_password_hash())

    def setup(self, password):
        if self.is_configured():
            raise AuthError("密碼已設定，請直接登入。")
        self._validate(password)
        self.repository.set_auth_password_hash(generate_password_hash(password))

    def verify(self, password):
        if not self.is_configured():
            return False
        if not isinstance(password, str) or not password:
            return False
        return check_password_hash(
            self.repository.get_auth_password_hash(), password
        )

    def change_password(self, current_password, new_password):
        if not self.is_configured():
            raise AuthError("尚未設定密碼。")
        if not self.verify(current_password):
            raise AuthError("目前密碼錯誤。")
        self._validate(new_password)
        if new_password == current_password:
            raise AuthError("新密碼不可與目前密碼相同。")
        self.repository.set_auth_password_hash(generate_password_hash(new_password))

    def _validate(self, password):
        if not isinstance(password, str):
            raise AuthError("密碼格式不正確。")
        if not self.MIN_PASSWORD_LENGTH <= len(password) <= self.MAX_PASSWORD_LENGTH:
            raise AuthError(
                f"密碼長度必須介於 {self.MIN_PASSWORD_LENGTH} 到 "
                f"{self.MAX_PASSWORD_LENGTH} 個字元。"
            )
