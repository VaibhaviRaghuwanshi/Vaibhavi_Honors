"""PySpark RDD parameter sweep and packaged epidemic metrics (Unit V).

Run with: spark-submit --py-files dist/assignment30_seir-0.1.0-py3-none-any.whl ...
"""

from .model import PolicyIntervention, SEIRSimulator


def summarize_run(parameters):
    """Worker-safe function returning summary values for one parameter setting."""
    probability, mobility, seed = parameters
    simulator = SEIRSimulator(population=400, days=20, seed=seed,
                              transmission_probability=probability)
    daily, _ = simulator.run(PolicyIntervention("sweep", mobility_multiplier=mobility,
                                                 transmission_multiplier=mobility))
    return {"transmission_probability": probability, "mobility": mobility,
            "seed": seed, "total_exposures": int(daily.new_exposures.sum()),
            "peak_infectious": int(daily.I.max())}


def run_spark_sweep(spark_context, parameter_sets):
    """Distribute independent Monte Carlo parameter sets over Spark workers."""
    rows = spark_context.parallelize(list(parameter_sets)).map(summarize_run).collect()
    return rows


def inspect_metrics_plan(spark, rows):
    """Create a DataFrame aggregation and print Catalyst's execution plan."""
    frame = spark.createDataFrame(rows)
    summary = frame.groupBy("mobility").avg("total_exposures", "peak_infectious")
    summary.explain(True)
    return summary
