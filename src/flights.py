import os
from pathlib import Path

import pyspark
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

from src.download import CARRIERS_PATH, DATA_DIR, RAW_DIR

SQL_DIR = DATA_DIR.parent / "sql"
LATE_MINUTES = 15


def get_spark():
    os.environ.setdefault("SPARK_HOME", str(Path(pyspark.__file__).resolve().parent))
    spark = (
        SparkSession.builder.master("local[*]")
        .appName("flight-delays")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.shuffle.partitions", "24")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .config("spark.local.dir", str(DATA_DIR / "spark_tmp"))
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def load_flights(spark):
    files = [str(path) for path in sorted(RAW_DIR.glob("*.parquet"))]
    raw = spark.read.parquet(*files)
    same_hour = Window.partitionBy("origin", "flight_date", "dep_hour")
    return (
        raw.withColumn("dep_hour", F.substring("sched_dep", 1, 2).cast("int") % 24)
        .withColumn("month", F.month("flight_date"))
        .withColumn("weekday", F.weekday("flight_date"))
        .withColumn("is_late", (F.col("arr_delay") >= LATE_MINUTES).cast("int"))
        .withColumn("departures_same_hour", F.count("*").over(same_hour))
    )


def load_carriers(spark):
    carriers = spark.read.csv(str(CARRIERS_PATH), header=True)
    return carriers.toDF("code", "name")


def register_views(spark):
    flights = load_flights(spark).cache()
    flights.createOrReplaceTempView("flights")
    load_carriers(spark).createOrReplaceTempView("carriers")
    return flights


def run_sql(spark, name):
    query = (SQL_DIR / f"{name}.sql").read_text()
    return spark.sql(query).toPandas()
