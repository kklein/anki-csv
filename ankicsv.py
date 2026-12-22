import csv
import tempfile
from pathlib import Path

import click
from anki.collection import Collection, ImportCsvRequest
from anki.import_export_pb2 import CsvMetadata, ImportResponse


def validate_lines(lines: list) -> int:
    keys = set()
    for line in lines:
        if not isinstance(line, list):
            raise ValueError("Parsing of csv file failed.")
        length = len(line)
        if length == 0:
            continue
        elif length == 1:
            element = line[0]
            # We tolerate comments indicated by a hash.
            if not hasattr(element, "__str__") or not str(element).startswith("#"):
                raise ValueError(
                    "A line had only 1 values; it was expected to contain two values.\n"
                    f"{str(line)}"
                )
        elif length == 2:
            new_key = line[0].strip()
            if new_key in keys:
                raise ValueError(f"Key {new_key} occurs several times.")
            if line[1].startswith(" "):
                raise ValueError(
                    "A response cannot start with an empty space." f"{str(line[1])}"
                )
            keys |= {new_key}
        else:
            raise ValueError(
                f"A line had {length} values "
                "it was expected to contain only two values.\n"
                f"{str(line)}"
            )
    return len(keys)


def _check_delimiter(metadata: CsvMetadata) -> None:
    if metadata.delimiter != CsvMetadata.COMMA:
        delimiter_name = CsvMetadata.Delimiter.Name(metadata.delimiter)
        raise ValueError(
            f"Anki detected delimiter {delimiter_name!r} instead of 'COMMA'. "
            "Add a '#separator:Comma' header directive."
        )


def _check_field_columns(metadata: CsvMetadata) -> None:
    field_columns = list(metadata.global_notetype.field_columns)
    if field_columns != [1, 2]:
        raise ValueError(
            f"Anki mapped field columns as {field_columns}; expected [1, 2]."
        )


def _check_note_counts(log: ImportResponse.Log, expected_count: int) -> None:
    if log.found_notes != expected_count:
        raise ValueError(
            f"Anki found {log.found_notes} notes, expected {expected_count}."
        )
    if len(log.new) != expected_count:
        raise ValueError(
            f"Anki imported {len(log.new)} new notes, expected {expected_count}."
        )


def _check_import_errors(log: ImportResponse.Log) -> None:
    checks = (
        ("duplicate", "duplicate notes"),
        ("conflicting", "conflicting notes"),
        ("empty_first_field", "notes with an empty first field"),
        ("missing_deck", "notes with a missing deck"),
        ("missing_notetype", "notes with a missing notetype"),
    )
    for attr, description in checks:
        entries = getattr(log, attr)
        if entries:
            raise ValueError(f"Anki reported {len(entries)} {description}.")


def validate_with_anki(file: Path, expected_count: int) -> None:
    """Import ``file`` into a temporary Anki collection and verify the result."""
    with tempfile.TemporaryDirectory() as tmpdir:
        col = Collection(str(Path(tmpdir) / "collection.anki2"))
        try:
            metadata = col.get_csv_metadata(path=str(file), delimiter=None)
            _check_delimiter(metadata)
            _check_field_columns(metadata)

            response = col.import_csv(
                ImportCsvRequest(path=str(file), metadata=metadata)
            )
            _check_note_counts(response.log, expected_count)
            _check_import_errors(response.log)
        finally:
            col.close()


def validate_file(file: Path) -> None:
    with open(file) as fh:
        print(f"Validating {file}.")
        reader = csv.reader(
            fh,
            quotechar='"',
            delimiter=",",
            quoting=csv.QUOTE_ALL,
            skipinitialspace=False,
        )
        expected_count = validate_lines(list(reader))
    validate_with_anki(file, expected_count)


@click.group()
def cli():
    pass


@cli.command("validate")
@click.argument(
    "csv_paths", type=click.Path(exists=True, file_okay=True, dir_okay=False), nargs=-1
)
def validate(csv_paths):
    for csv_path in csv_paths:
        path = Path(csv_path)
        validate_file(path)
