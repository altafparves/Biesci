"""Year inference from file names, including ranges."""

import pytest
from app.services.ingestion_service import infer_file_metadata, infer_year


@pytest.mark.parametrize(
    "name,expected",
    [
        ("UAS 2017:2018:2019.pdf", 2019),
        ("Final_2021/2022.pdf", 2022),
        ("Final_2021-2022.pdf", 2022),
        ("Midterm 2020-2021.pdf", 2021),
        ("UTS_2021_2022.pdf", 2022),
        ("Final 2021/22.pdf", 2022),
        ("Final_2024.pdf", 2024),
        ("scan 2023 final 2024.png", 2024),
        ("IMG_20240315.jpg", None),
        ("Final.pdf", None),
    ],
)
def test_infer_year(name, expected):
    assert infer_year(name) == expected


def test_infer_file_metadata_uses_range_end_and_falls_back_to_current_year():
    year, exam_type, _, _ = infer_file_metadata("UAS 2017:2018:2019.pdf")
    assert (year, exam_type) == (2019, "Final")
    year, _, _, _ = infer_file_metadata("notes.pdf")
    assert year >= 2025
