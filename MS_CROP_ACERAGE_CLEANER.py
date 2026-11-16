
import pandas as pd


# Counties with weather/agriculture stations
station_counties = [
    "BOLIVAR",
    "COAHOMA",
    "SUNFLOWER"
]

# Counties surrounding the station counties
surrounding_counties = [
    "HUMPHREYS",
    "LEFLORE",
    "QUITMAN",
    "TALLAHATCHIE",
    "TUNICA",
    "WASHINGTON"
]

study_counties = station_counties + surrounding_counties


# Read original dataset
raw = pd.read_csv(
    "OriginalDatasets/MISSISSIPPI_CROP_ACREAGE_RAW_20261106.csv",
    dtype=str,
    keep_default_na=False
)


# Standardize county names
county_original = raw["County"].copy()

raw["County"] = (
    raw["County"]
    .str.strip()
    .str.upper()
)

county_changes = (county_original != raw["County"]).sum()


# Filter dataset to Mississippi and study counties
cleaned = raw[
    (raw["State"].str.strip().str.upper() == "MISSISSIPPI") &
    (raw["Geo Level"].str.strip().str.upper() == "COUNTY") &
    (raw["County"].isin(study_counties))
].copy()


# Identify station counties and surrounding counties
cleaned["STUDY_AREA_GROUP"] = cleaned["County"].apply(
    lambda county: (
        "STATION COUNTY"
        if county in station_counties
        else "SURROUNDING COUNTY"
    )
)


# Remove unnecessary columns
columns_to_drop = [
    "Program",
    "Week Ending",
    "State ANSI",
    "Ag District",
    "Ag District Code",
    "County ANSI",
    "Zip Code",
    "Region",
    "watershed_code",
    "Watershed",
    "Domain Category"
]

cleaned = cleaned.drop(
    columns=columns_to_drop,
    errors="ignore"
)


# Convert Value to numeric
cleaned["Value"] = pd.to_numeric(
    cleaned["Value"]
    .astype("string")
    .str.replace(",", "", regex=False),
    errors="raise"
)


# Add Unit column
cleaned["Unit"] = "Acres"


# Move Unit directly behind Value
columns = cleaned.columns.tolist()

columns.insert(
    columns.index("Value") + 1,
    columns.pop(columns.index("Unit"))
)

cleaned = cleaned[columns]


# Identify missing CV values
cleaned["CV (%)"] = cleaned["CV (%)"].replace(
    r"^\s*$",
    pd.NA,
    regex=True
)

cleaned["CV_Missing"] = cleaned["CV (%)"].isna()


# Calculate IQR limits separately for each Data Item
grouped = cleaned.groupby("Data Item")["Value"]

cleaned["Q1"] = grouped.transform(
    lambda values: values.quantile(0.25)
)

cleaned["Q3"] = grouped.transform(
    lambda values: values.quantile(0.75)
)

cleaned["IQR"] = cleaned["Q3"] - cleaned["Q1"]


# Calculate statistical and practical lower limits
cleaned["IQR_Statistical_Lower"] = (
    cleaned["Q1"] - (1.5 * cleaned["IQR"])
)

cleaned["IQR_Lower_Limit"] = (
    cleaned["IQR_Statistical_Lower"].clip(lower=0)
)

cleaned["IQR_Upper_Limit"] = (
    cleaned["Q3"] + (1.5 * cleaned["IQR"])
)


# Flag IQR outliers
cleaned["IQR_Outlier"] = (
    (cleaned["Value"] < cleaned["IQR_Lower_Limit"]) |
    (cleaned["Value"] > cleaned["IQR_Upper_Limit"])
)


# Identify and display outlier observations
outliers = cleaned.loc[
    cleaned["IQR_Outlier"],
    [
        "Year",
        "County",
        "Data Item",
        "Value",
        "IQR_Lower_Limit",
        "IQR_Upper_Limit"
    ]
]

print("\nIQR Outliers:")
print(outliers.to_string(index=False))


# Convert all column names to uppercase
cleaned.columns = cleaned.columns.str.upper()


# Export cleaned dataset
cleaned.to_csv(
    "CleanDatasets/MISSISSIPPI_CROP_ACREAGE_CLEANED_20261113.csv",
    index=False,
    na_rep="N/A"
)


# Print summary
print("\nCleaning Summary")
print("----------------")
print(f"Original records: {len(raw)}")
print(f"Cleaned records: {len(cleaned)}")
print(f"County names standardized: {county_changes}")
print(f"Missing CV values: {cleaned['CV_MISSING'].sum()}")
print(f"IQR outliers flagged: {cleaned['IQR_OUTLIER'].sum()}")

print("\nCleaned dataset exported successfully.")
