import io
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow.csv as pv
import pyarrow.parquet as pq
import requests

YEAR = 2025
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_DIR = DATA_DIR / "raw"
CARRIERS_PATH = DATA_DIR / "carriers.csv"

FLIGHTS_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)
CARRIERS_URL = "https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_haVdhR_PNeeVRef"

COLUMNS = {
    "FlightDate": "flight_date",
    "Reporting_Airline": "carrier",
    "Tail_Number": "tail_number",
    "Origin": "origin",
    "Dest": "dest",
    "CRSDepTime": "sched_dep",
    "CRSArrTime": "sched_arr",
    "DepDelay": "dep_delay",
    "ArrDelay": "arr_delay",
    "Cancelled": "cancelled",
    "Diverted": "diverted",
    "Distance": "distance",
    "CarrierDelay": "carrier_delay",
    "WeatherDelay": "weather_delay",
    "NASDelay": "nas_delay",
    "SecurityDelay": "security_delay",
    "LateAircraftDelay": "late_aircraft_delay",
}


def download_month(month):
    target = RAW_DIR / f"flights_{YEAR}_{month:02d}.parquet"
    if target.exists():
        return target
    response = requests.get(FLIGHTS_URL.format(year=YEAR, month=month), timeout=300)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        csv_name = next(name for name in archive.namelist() if name.endswith(".csv"))
        with archive.open(csv_name) as csv_file:
            table = pv.read_csv(
                csv_file,
                convert_options=pv.ConvertOptions(
                    include_columns=list(COLUMNS),
                    column_types={"CRSDepTime": "string", "CRSArrTime": "string"},
                    strings_can_be_null=True,
                ),
            )
    pq.write_table(table.rename_columns(list(COLUMNS.values())), target)
    print(f"{target.name}: {table.num_rows:,} rows")
    return target


def download_carriers():
    if CARRIERS_PATH.exists():
        return
    response = requests.get(CARRIERS_URL, timeout=60)
    response.raise_for_status()
    CARRIERS_PATH.write_bytes(response.content)


def download_all():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    download_carriers()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(download_month, range(1, 13)))


if __name__ == "__main__":
    download_all()
