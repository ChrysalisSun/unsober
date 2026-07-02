from src.common.security import mask_credential


def test_mask_credential_normal() -> None:
    assert mask_credential("sk-abcdefghij1234") == "sk-***1234"


def test_mask_credential_short() -> None:
    assert mask_credential("abc") == "***"


def test_mask_credential_empty() -> None:
    assert mask_credential("") == ""
