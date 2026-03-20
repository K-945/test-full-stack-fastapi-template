from typing import Optional, Tuple

import bcrypt


class PasswordManager:
    """
    密码管理类，统一处理密码哈希和验证
    使用 bcrypt 确保兼容性
    """

    def __init__(self):
        pass

    def hash(self, password: str) -> str:
        """生成密码哈希"""
        password_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password_bytes, salt)
        return hashed.decode("utf-8")

    def verify_and_update(
        self, plain_password: str, hashed_password: str
    ) -> Tuple[bool, Optional[str]]:
        """验证密码并在需要时更新哈希"""
        password_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")
        
        try:
            if bcrypt.checkpw(password_bytes, hashed_bytes):
                # 验证成功，检查是否需要重新哈希（这里简化为不需要更新）
                return (True, None)
            return (False, None)
        except Exception:
            return (False, None)


# 全局实例，便于使用
password_manager = PasswordManager()
