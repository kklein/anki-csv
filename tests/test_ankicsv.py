from pathlib import Path

import pytest

from ankicsv import validate_file


@pytest.mark.parametrize(
    "file, expected_success",
    [
        ("missing_value.csv", False),
        ("duplicate_key.csv", False),
        ("superfluous_comma.csv", False),
        ("starting_emptyspace.csv", False),
        ("multiline.csv", True),
        ("escaped_comma.csv", True),
        ("comment.csv", True),
    ],
)
def test_validate(file, expected_success):
    path = Path(__file__).parent / file
    print(path)
    if expected_success:
        validate_file(path)
    else:
        with pytest.raises(ValueError):
            validate_file(path)


def test_wrong_detected_delimiter(tmp_path):
    csv_file = tmp_path / "pipe_in_math.csv"
    csv_file.write_text(
        r"Propensity score,\(\Pr[T|X]\)" + "\n"
        r"Conditional,\(\mathbb{E}[Y|X]\)" + "\n"
    )
    with pytest.raises(ValueError, match="PIPE"):
        validate_file(csv_file)


def test_separator_header_fixes_delimiter_detection(tmp_path):
    csv_file = tmp_path / "pipe_in_math_with_header.csv"
    csv_file.write_text(
        "#deck:Causal Inference\n"
        "#separator:Comma\n"
        "\n"
        r"Propensity score,\(\Pr[T|X]\)" + "\n"
        r"Conditional,\(\mathbb{E}[Y|X]\)" + "\n"
    )
    validate_file(csv_file)
