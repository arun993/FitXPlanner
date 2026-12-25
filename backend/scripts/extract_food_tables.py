"""Extract the food composition tables FitPlanner imports into compact CSV files.

Developers run this only when the source data changes; the CSV files it writes are committed
under app/data/foods/, so neither the app nor Docker needs network access to seed foods.

    npm pack @ifct2017/compositions@2.0.9 fda-nutrient-database@1.0.2
    python scripts/extract_food_tables.py ifct2017-compositions-2.0.9.tgz \
        fda-nutrient-database-1.0.2.tgz

Each tarball is checked against the integrity hash the npm registry publishes, so the
extract is reproducible. See app/data/foods/SOURCES.md for licences and citations.
"""

import argparse
import base64
import csv
import hashlib
import io
import sys
import tarfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "app" / "data" / "foods"

# `npm view <package>@<version> dist.integrity`
INTEGRITY = {
    "ifct2017-compositions-2.0.9.tgz": "sha512-ir8tb2r9k8OWAOWBDiljLuB5MD6dy4/ct+kLuNgyRGqH0PVpI+totq+NCkvP7+gX12O3qp0uPPbuHGzwgN2uLA==",  # noqa: E501
    "fda-nutrient-database-1.0.2.tgz": "sha512-pUebhBfCDukmJtXdw7IDtEp1idF7zYWymKFw4zVyPXKY/28gy+Ob05eCnJKIlI6mHweiDXBFO1EMrrbW2YZl5A==",  # noqa: E501
}

# IFCT 2017 columns (code; unit per 100 g of edible portion, from @ifct2017/representations).
IFCT_COLUMNS = {
    "code": "Food Code; code",
    "name": "Food Name; name",
    "group": "Food Group; grup",
    "local_names": "Local Name; lang",
    "energy_kj": "Energy; enerc",  # kJ
    "water_g": "Moisture; water",
    "protein_g": "Protein; protcnt",
    "fat_g": "Total Fat; fatce",
    "carbs_g": "Carbohydrate; choavldf",  # available carbohydrate, by difference
    "fibre_g": "Dietary Fiber; fibtg",  # total dietary fibre
    "sugar_g": "Free Sugars; fsugar",
    "sodium_g": "Sodium (Na); na",  # grams (factor 1000 to mg)
    "calcium_g": "Calcium (Ca); ca",
    "iron_g": "Iron (Fe); fe",
}

# USDA SR28 ABBREV.txt field positions (sr28_doc.pdf p. 44; per 100 g edible portion).
USDA_FIELDS = {
    "ndb_no": 0,
    "water_g": 2,
    "energy_kcal": 3,
    "protein_g": 4,
    "fat_g": 5,
    "carbs_g": 7,  # carbohydrate, by difference
    "fibre_g": 8,
    "sugar_g": 9,
    "calcium_mg": 10,
    "iron_mg": 11,
    "sodium_mg": 15,
    "weight1_g": 48,
    "weight1_desc": 49,
    "weight2_g": 50,
    "weight2_desc": 51,
}

# SR28 foods FitPlanner uses: foods IFCT 2017 lacks, plus raw/cooked pairs whose moisture
# gives cooked yields (app/data/foods/catalog.py).
USDA_SELECTED = [
    "01001", "01079", "01116", "08120", "08121", "12006", "14058", "16032", "16033",
    "16056", "16057", "16069", "16070", "16080", "16081", "16101", "16102", "16108",
    "16109", "16117", "16120", "16157", "16398", "16426", "18069", "18075", "19296",
    "19335", "20036", "20037", "20044", "20445", "01123", "04042", "01003",
]  # fmt: skip


def verify(path: Path) -> bytes:
    data = path.read_bytes()
    expected = INTEGRITY.get(path.name)
    if expected is None:
        sys.exit(f"Unknown file {path.name}; expected one of {sorted(INTEGRITY)}")
    actual = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    if actual != expected:
        sys.exit(f"{path.name}: integrity mismatch\n  expected {expected}\n  actual   {actual}")
    return data


def member(data: bytes, name: str) -> str:
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        file = archive.extractfile(f"package/{name}")
        if file is None:
            sys.exit(f"{name} not found in the tarball")
        raw = file.read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")  # SR28 text files


def extract_ifct(data: bytes) -> list[dict[str, str]]:
    rows = csv.DictReader(io.StringIO(member(data, "index.csv")))
    return [{key: row[column].strip() for key, column in IFCT_COLUMNS.items()} for row in rows]


def extract_usda(data: bytes) -> list[dict[str, str]]:
    def records(text: str):
        for line in text.splitlines():
            if line.strip():
                yield [field.strip("~") for field in line.split("^")]

    descriptions = {fields[0]: fields[2] for fields in records(member(data, "data/FOOD_DES.txt"))}
    values = {fields[0]: fields for fields in records(member(data, "data/ABBREV.txt"))}
    missing = [ndb for ndb in USDA_SELECTED if ndb not in values]
    if missing:
        sys.exit(f"SR28 foods not found: {missing}")
    out = []
    for ndb in USDA_SELECTED:
        fields = values[ndb]
        row = {key: fields[index].strip() for key, index in USDA_FIELDS.items()}
        row["description"] = descriptions[ndb]
        out.append(row)
    return out


def write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {path.relative_to(OUT_DIR.parents[2])}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract FitPlanner's food composition CSVs.")
    parser.add_argument("ifct_tarball", type=Path)
    parser.add_argument("usda_tarball", type=Path)
    args = parser.parse_args()

    write(OUT_DIR / "ifct2017.csv", extract_ifct(verify(args.ifct_tarball)))
    write(OUT_DIR / "usda_sr28.csv", extract_usda(verify(args.usda_tarball)))


if __name__ == "__main__":
    main()
