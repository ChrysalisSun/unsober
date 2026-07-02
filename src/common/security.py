"""安全工具：凭证掩码等。日志中输出凭证前必须先掩码。"""


def mask_credential(value: str, visible_suffix: int = 4) -> str:
    """将凭证掩码为 `xx-***xxxx` 形式，仅保留末尾若干字符。"""
    if not value:
        return ""
    if len(value) <= visible_suffix:
        return "***"
    prefix = value[:3] if len(value) > visible_suffix + 3 else ""
    return f"{prefix}***{value[-visible_suffix:]}"
