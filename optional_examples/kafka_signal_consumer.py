"""OPTIONAL / NOT EXECUTED: Kafka consumer sketch for disruption signals.

In production, weather/port signals would stream in and land in bronze
with the same contract checks used by contracts.py before reaching silver.
"""
# from kafka import KafkaConsumer
# consumer = KafkaConsumer("disruption-signals", value_deserializer=json.loads)
# for message in consumer:
#     land_in_bronze(message.value)  # then contract validation -> silver
