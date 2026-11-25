import pytest

from swish.identity.names import normalize_name
from swish.seasons import season_id_from_label, season_label, season_range


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Luka Dončić", "luka doncic"),
        ("Nikola Jokić", "nikola jokic"),
        ("Dario Šarić", "dario saric"),
        ("Đorđe Test", "dorde test"),  # Đ does not decompose under NFKD
        ("Shaquille O'Neal", "shaquille oneal"),
        ("Shaquille O’Neal", "shaquille oneal"),
        ("J.J. Redick", "jj redick"),
        ("Gary Payton II", "gary payton"),
        ("Tim Hardaway Jr.", "tim hardaway"),
        ("Karl-Anthony Towns", "karl anthony towns"),
        ("  Extra   Spaces ", "extra spaces"),
        ("V", "v"),  # a lone token is never stripped as a suffix
    ],
)
def test_normalize_name(raw: str, expected: str) -> None:
    assert normalize_name(raw) == expected


def test_season_labels() -> None:
    assert season_label(2025) == "2025-26"
    assert season_label(1999) == "1999-00"
    assert season_id_from_label("1999-00") == 1999
    with pytest.raises(ValueError):
        season_id_from_label("2025-27")
    assert season_range(2023, 2025) == [2023, 2024, 2025]
