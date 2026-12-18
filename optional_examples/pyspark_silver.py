"""OPTIONAL / NOT EXECUTED: PySpark bronze->silver sketch for larger volumes."""
# from pyspark.sql import SparkSession, functions as F
# spark = SparkSession.builder.appName("silver-purchase-orders").getOrCreate()
# bronze = spark.read.json("bronze/purchase_orders")
# silver = (bronze
#     .withColumn("quantity", F.coalesce("quantity", "qty"))  # schema drift
#     .filter(F.col("quantity") > 0))
# silver.write.mode("overwrite").saveAsTable("silver_purchase_orders")
