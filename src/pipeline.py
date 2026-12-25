"""Pipeline ETL dataset otomotif.

Jalankan dari folder project: python src/pipeline.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_DIR / "data" / "raw" / "automobileEDA_dirty_training.csv"
PROCESSED_PATH = PROJECT_DIR / "data" / "processed" / "automobileEDA_processed.csv"

CATEGORICAL_COLUMNS = [
    "make", "aspiration", "num-of-doors", "body-style", "drive-wheels",
    "engine-location", "engine-type", "num-of-cylinders", "fuel-system",
    "horsepower-binned",
]
INCONSISTENT_COLUMNS = ["make", "body-style", "drive-wheels", "fuel-system"]

# Urutan hari dan bulan dipastikan dari data: tanggal naik satu hari per baris.
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"]

ENGINE_SPEC = ["engine-type", "engine-size", "bore", "stroke"]

SCALED_COLUMNS = ["curb-weight", "engine-size", "horsepower"]
NUMBER_WORDS = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "twelve": 12,
}
ORDINAL_MAPS = {
    "num-of-doors": NUMBER_WORDS,
    "num-of-cylinders": NUMBER_WORDS,
    "horsepower-binned": {"Low": 0, "Medium": 1, "High": 2},
}
ONE_HOT_COLUMNS = [
    "body-style", "drive-wheels", "aspiration", "engine-type", "engine-location",
    "fuel-system",
]


def print_title(title):
    print(f"\n=== {title} ===")


def load_data(path):
    """Extract: membaca CSV mentah."""
    return pd.read_csv(path)


def inspect_data(df):
    """Transform: menampilkan kondisi awal data tanpa mengubahnya."""
    print_title("Lima baris pertama")
    print(df.head())

    print_title("Ukuran dataset")
    print(f"{df.shape[0]} baris, {df.shape[1]} kolom")

    print_title("Nama kolom, tipe data, dan missing values")
    print(pd.DataFrame({"tipe": df.dtypes, "missing": df.isna().sum()}))

    print_title("Duplicate records")
    print(f"{df.duplicated().sum()} baris")

    print_title("Nilai unik kolom kategorikal")
    for column in CATEGORICAL_COLUMNS:
        print(f"{column}: {df[column].unique().tolist()}")

    print_title("Statistik kolom numerik")
    print(df.describe().T[["min", "50%", "max"]])


def parse_dates(text):
    """Membaca tiap format secara eksplisit, karena 02/01 dan 01-03 bermakna ganda."""
    dates = pd.to_datetime(text, format=DATE_FORMATS[0], errors="coerce")
    for date_format in DATE_FORMATS[1:]:
        dates = dates.fillna(pd.to_datetime(text, format=date_format, errors="coerce"))
    if dates.isna().sum() > text.isna().sum():
        raise ValueError("Ada format transaction_date yang belum dikenali.")
    return dates


def fill_missing(df):
    """Mengisi nilai kosong memakai kolom lain yang berkaitan."""
    # Berlaku untuk data ini karena satu baris mewakili satu hari berurutan.
    next_day = df["transaction_date"].shift() + pd.Timedelta(days=1)
    df["transaction_date"] = df["transaction_date"].fillna(next_day)

    same_engine = df.groupby(ENGINE_SPEC)["make"]
    only_brand = same_engine.transform("first").where(same_engine.transform("nunique") == 1)
    df["make"] = df["make"].fillna(only_brand).fillna("unknown")

    common_doors = df.groupby("body-style")["num-of-doors"].transform(lambda s: s.mode()[0])
    df["num-of-doors"] = df["num-of-doors"].fillna(common_doors)

    group_median = df.groupby("horsepower-binned")["horsepower"].transform("median")
    df["horsepower"] = df["horsepower"].fillna(group_median)

    # Batas mengikuti label yang sudah ada: Low <= 101, Medium 102-155, High >= 156.
    power_group = pd.cut(
        df["horsepower"], [0, 101, 155, np.inf], labels=["Low", "Medium", "High"]
    )
    df["horsepower-binned"] = df["horsepower-binned"].fillna(power_group.astype(str))

    df["stroke"] = df["stroke"].fillna(df["stroke"].median())

    # price calon target model, jadi barisnya dihapus dan tidak ditebak.
    return df.dropna(subset=["price"])


def clean_data(df):
    """Transform: membersihkan data dan melaporkan perubahannya."""
    clean = df.copy()

    for column in INCONSISTENT_COLUMNS:
        clean[column] = clean[column].str.strip().str.lower()
    clean["make"] = clean["make"].replace("peugot", "peugeot")
    clean["drive-wheels"] = clean["drive-wheels"].replace("awd", "4wd")
    # mpfi adalah sistem injeksi bensin; semua mobil diesel lain di data memakai idi.
    clean.loc[clean["diesel"] == 1, "fuel-system"] = "idi"
    clean["transaction_date"] = parse_dates(clean["transaction_date"])

    duplicates = clean.duplicated().sum()
    clean = fill_missing(clean.drop_duplicates())

    print_title("Hasil cleaning")
    print(f"Jumlah baris    : {len(df)} menjadi {len(clean)}")
    print(f"Missing values  : {df.isna().sum().sum()} menjadi {clean.isna().sum().sum()}")
    print(f"Duplikat dihapus: {duplicates} baris")
    print(f"Tanpa price     : {len(df) - duplicates - len(clean)} baris dihapus")
    print("Kolom yang berubah (jumlah sel):")
    before = df.loc[clean.index]
    for column in clean.columns:
        changed = (before[column].astype(str) != clean[column].astype(str)).sum()
        if changed:
            print(f"  {column}: {changed}")

    return clean.reset_index(drop=True)


def transform_data(df):
    """Transform: Min-Max Scaling dan encoding."""
    result = df.copy()

    for column in SCALED_COLUMNS:
        low, high = result[column].min(), result[column].max()
        result[f"{column}_scaled"] = (result[column] - low) / (high - low)

    for column, mapping in ORDINAL_MAPS.items():
        result[column] = result[column].map(mapping)

    result = pd.get_dummies(result, columns=ONE_HOT_COLUMNS, dtype=int)

    if result.isna().any().any():
        raise ValueError("Ada nilai yang belum tertangani oleh cleaning atau encoding.")

    print_title("Contoh Min-Max Scaling")
    print(result[[c for name in SCALED_COLUMNS for c in (name, f"{name}_scaled")]].head())
    print_title("Contoh encoding: sebelum")
    print(df[[*ORDINAL_MAPS, "body-style"]].head())
    print_title("Contoh encoding: sesudah")
    body_columns = [c for c in result.columns if c.startswith("body-style_")]
    print(result[[*ORDINAL_MAPS, *body_columns]].head())

    return result


def save_data(df, path):
    """Load: menyimpan hasil sebagai file baru."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print_title("Processed dataset tersimpan")
    print(f"{path.relative_to(PROJECT_DIR)} ({df.shape[0]} baris, {df.shape[1]} kolom)")


def main():
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 160)

    raw = load_data(RAW_PATH)
    inspect_data(raw)
    clean = clean_data(raw)
    processed = transform_data(clean)
    save_data(processed, PROCESSED_PATH)


if __name__ == "__main__":
    main()
