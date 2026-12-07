
import json
import boto3
from datetime import datetime, timezone

dynamodb = boto3.resource("dynamodb")
orders_table = dynamodb.Table("Orders")


def lambda_handler(event, context):

    print("Received SQS event")

    for record in event.get("Records", []):

        try:
            # Read SQS message
            message = json.loads(record["body"])

            print("Order message:", message)

            # Validate event
            if message.get("eventType") != "ORDER_PLACED":
                raise ValueError("Unsupported event type")

            order_id = message.get("orderId")

            if not order_id:
                raise ValueError("orderId is missing")

            processed_time = datetime.now(
                timezone.utc
            ).isoformat()

            # Update existing order
            orders_table.update_item(
                Key={
                    "orderId": order_id
                },
                UpdateExpression=(
                    "SET #status = :status, "
                    "processedAt = :processedAt"
                ),
                ConditionExpression="attribute_exists(orderId)",
                ExpressionAttributeNames={
                    "#status": "status"
                },
                ExpressionAttributeValues={
                    ":status": "PROCESSING",
                    ":processedAt": processed_time
                }
            )

            print(
                "Order processed successfully:",
                order_id
            )

        except Exception as error:
            print("Order processing failed:", str(error))
            raise

    return {
        "statusCode": 200,
        "body": "Order messages processed successfully"
    }
