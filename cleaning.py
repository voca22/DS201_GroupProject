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


# DATA CLEANING & LOADING: DETAIL OF EXPENSES

def clean_expenses_df(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = raw_df.copy()
    initial_rows = len(df)

    df.columns = [str(c).strip() for c in df.columns]

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = (
            df[col]
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
        df.loc[df[col].isin(["", "nan", "None", "null", "NaN"]), col] = np.nan

    if "Type" in df.columns:
        df["Type"] = df["Type"].str.title()

    if "Allocation_Method" in df.columns:
        df["Allocation_Method"] = df["Allocation_Method"].str.title()

    raw_unique_divisions = df["Division"].nunique(dropna=True) if "Division" in df.columns else 0

    if "Division" in df.columns:
        division_fixes = {
            "Office Of General Counsel Division": "Office Of General Counsel",
        }
        df["Division"] = df["Division"].replace(division_fixes)

    if "Department" in df.columns:
        df["Department"] = df["Department"].fillna("Unspecified / Non-Dept")
    else:
        df["Department"] = "Unspecified / Non-Dept"

    for num_col in ["Fiscal_Year", "Labor_and_Fringe__in__000s_", "Material_and_Services__in__000s", "ObjectId"]:
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    df = df.dropna(subset=["Fiscal_Year", "Type", "Division"])
    df["Fiscal_Year"] = df["Fiscal_Year"].astype(int)
    if "ObjectId" in df.columns:
        df["ObjectId"] = df["ObjectId"].astype("Int64")

    df["Labor_and_Fringe__in__000s_"] = df["Labor_and_Fringe__in__000s_"].fillna(0.0)
    df["Material_and_Services__in__000s"] = df["Material_and_Services__in__000s"].fillna(0.0)
    df["Total_Expense__in__000s"] = (
        df["Labor_and_Fringe__in__000s_"] + df["Material_and_Services__in__000s"]
    )

    if "Notes" in df.columns and df["Notes"].isna().all():
        df = df.drop(columns=["Notes"])

    before_dedup = len(df)
    dedup_cols = [c for c in ["Type", "Fiscal_Year", "Allocation_Method", "Division", "Department"] if c in df.columns]
    df = df.drop_duplicates(subset=dedup_cols, keep="first")
    duplicates_removed = before_dedup - len(df)

    df = df.sort_values(["Fiscal_Year", "Type", "Division"]).reset_index(drop=True)
    cleaned_unique_divisions = df["Division"].nunique(dropna=True)

    audit = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "raw_unique_divisions": raw_unique_divisions,
        "cleaned_unique_divisions": cleaned_unique_divisions,
    }
    return df, audit

# # DATA CLEANING & LOADING: 2020 DECENNIAL DHC TABLE P8
# def clean_p8_df(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
#     df = raw_df.copy()
#     initial_rows = len(df)

#     df.columns = [str(c).strip() for c in df.columns]
#     label_col = df.columns[0]
#     count_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]

#     df["Category"] = (
#         df[label_col]
#         .astype(str)
#         .str.replace("\xa0", " ", regex=False)
#         .str.replace(r"\s+", " ", regex=True)
#         .str.strip()
#     )
#     df.loc[df["Category"].isin(["", "nan", "None"]), "Category"] = np.nan

#     df["Population"] = (
#         df[count_col]
#         .astype(str)
#         .str.replace(",", "", regex=False)
#         .str.replace("\xa0", " ", regex=False)
#         .str.strip()
#     )
#     df["Population"] = pd.to_numeric(df["Population"], errors="coerce")

#     df = df.dropna(subset=["Category", "Population"]).copy()
#     df["Population"] = df["Population"].astype(int)

#     before_dedup = len(df)
#     df = df.drop_duplicates(subset=["Category"], keep="first").reset_index(drop=True)
#     duplicates_removed = before_dedup - len(df)

#     total_row = df[df["Category"] == "Total:"]
#     total_pop = int(total_row["Population"].iloc[0]) if not total_row.empty else int(df["Population"].max())

#     df["Share_Pct"] = ((df["Population"] / total_pop) * 100).round(2) if total_pop > 0 else 0.0

#     # Categorize hierarchy for easy filtering & charting
#     one_race_items = {
#         "White alone",
#         "Black or African American alone",
#         "American Indian and Alaska Native alone",
#         "Asian alone",
#         "Native Hawaiian and Other Pacific Islander alone",
#         "Some Other Race alone",
#     }
#     multi_summary_items = {
#         "Population of two races:",
#         "Population of three races:",
#         "Population of four races:",
#         "Population of five races:",
#         "Population of six races:",
#     }

#     def classify_row(cat: str) -> str:
#         if cat == "Total:":
#             return "Total"
#         if cat in {"Population of one race:", "Population of two or more races:"}:
#             return "Major Subtotal"
#         if cat in one_race_items:
#             return "One Race"
#         if cat in multi_summary_items:
#             return "Multi-Race Count"
#         return "Specific Multi-Race Combination"

#     df["Row_Type"] = df["Category"].apply(classify_row)

#     audit = {
#         "initial_rows": initial_rows,
#         "cleaned_rows": len(df),
#         "duplicates_removed": duplicates_removed,
#         "total_population": total_pop,
#         "geography": count_col,
#     }
#     return df, audit


# def load_p8_data() -> tuple[pd.DataFrame | None, dict | None, str]:
#     path = Path("DECENNIALDHC2020.P8-2026-11-22T233355.xlsx")
#     if path.exists():
#         raw = pd.read_excel(path, sheet_name="Data")
#         cleaned, audit = clean_p8_df(raw)
#         return cleaned, audit, f"Loaded `{path.name}`"
#     return None, None, "Could not find `DECENNIALDHC2020.P8-2026-11-22T233355.xlsx` in the app folder."