from src import charts, model
from src.download import DATA_DIR, download_all
from src.flights import get_spark, register_views, run_sql


def main():
    download_all()
    charts.apply_style()

    spark = get_spark()
    flights = register_views(spark)

    charts.plot_months(run_sql(spark, "monthly"))
    charts.plot_hours(run_sql(spark, "hours"))
    charts.plot_propagation(run_sql(spark, "propagation"))
    charts.plot_carriers(run_sql(spark, "carriers"))

    train, validation, test = model.split_by_time(flights)
    spark.stop()
    print(f"train {len(train):,}, validation {len(validation):,}, test {len(test):,}")

    models = model.train_models(train)
    results = model.evaluate(models, validation, test)
    results.round(4).to_csv(DATA_DIR.parent / "reports" / "metrics.csv")
    print(results.round(3).T.to_string())

    best = models[results["roc_auc"].idxmax()]
    deciles = model.late_share_by_decile(test[model.TARGET], model.predict(best, test))
    charts.plot_deciles(deciles, test[model.TARGET].mean())
    charts.plot_importance(model.feature_importance(best, test))


if __name__ == "__main__":
    main()
