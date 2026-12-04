from pathlib import Path
import numpy as np
import pandas as pd

REMOVED_MODES = {"Heavy Rail", "Trackless Trolley"}

MONTH_LABELS = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}

# DATA CLEANING & LOADING: RIDERSHIP
def clean_ridership_df(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = raw_df.copy()
    initial_rows = len(df)

    df.columns = [str(c).strip() for c in df.columns]

    rename_map = {}
    for c in df.columns:
        low = c.lower()
        if low in {"calendar_year", "year"} and "Calendar_Year" not in df.columns:
            rename_map[c] = "Calendar_Year"
        elif low in {"calendar_month", "month"} and "Calendar_Month" not in df.columns:
            rename_map[c] = "Calendar_Month"
    if rename_map:
        df = df.rename(columns=rename_map)

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()
        df.loc[df[col].isin(["", "nan", "None", "null"]), col] = np.nan

    if "Mode" in df.columns:
        df["Mode"] = df["Mode"].str.replace(r"\s+", " ", regex=True).str.title()
        df["Mode"] = df["Mode"].replace({"Cct": "CCT"})

    for num_col in ["Calendar_Year", "Calendar_Month", "Average_Daily_Ridership", "ObjectId"]:
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    df = df.dropna(subset=["Calendar_Year", "Calendar_Month", "Mode", "Average_Daily_Ridership"])
    df["Calendar_Year"] = df["Calendar_Year"].astype(int)
    df["Calendar_Month"] = df["Calendar_Month"].astype(int)
    df["Month_Name"] = pd.Categorical(
    df["Calendar_Month"].map(MONTH_LABELS),
        categories=list(MONTH_LABELS.values()),
        ordered=True,
    )
    if "ObjectId" in df.columns:
        df["ObjectId"] = df["ObjectId"].astype("Int64")

    df = df[df["Average_Daily_Ridership"] >= 0]

    # remove Heavy Rail and Trackless Trolley
    before_mode_filter = len(df)
    df = df[~df["Mode"].isin(REMOVED_MODES)].copy()
    removed_mode_rows = before_mode_filter - len(df)

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["Calendar_Year", "Calendar_Month", "Mode"], keep="first")
    duplicates_removed = before_dedup - len(df)

    df = df.sort_values(["Calendar_Year", "Calendar_Month", "Mode"]).reset_index(drop=True)
    months_per_year = df.groupby("Calendar_Year")["Calendar_Month"].nunique().to_dict()

    audit = {
        "initial_rows": initial_rows,
        "removed_mode_rows": removed_mode_rows,
        "duplicates_removed": duplicates_removed,
        "cleaned_rows": len(df),
        "months_per_year": months_per_year,
    }
    return df, audit


def load_ridership_data() -> tuple[pd.DataFrame | None, dict | None, str]:
    excel_path = Path("Average_Daily_Ridership_By_Mode.csv.xlsx")
    csv_path = Path("Average_Daily_Ridership_By_Mode.csv")

    if excel_path.exists():
        raw = pd.read_excel(excel_path, sheet_name="Average_Daily_Ridership_By_Mode")
        cleaned, audit = clean_ridership_df(raw)
        return cleaned, audit, f"Loaded & cleaned `{excel_path.name}` (Heavy Rail & Trackless Trolley excluded)"
    if csv_path.exists():
        raw = pd.read_csv(csv_path)
        cleaned, audit = clean_ridership_df(raw)
        return cleaned, audit, f"Loaded & cleaned `{csv_path.name}` (Heavy Rail & Trackless Trolley excluded)"

    return None, None, "Could not find `Average_Daily_Ridership_By_Mode.csv.xlsx` in the app folder."