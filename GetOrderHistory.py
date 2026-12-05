
import json
import boto3
from decimal import Decimal
from boto3.dynamodb.conditions import Attr

dynamodb = boto3.resource("dynamodb")
orders_table = dynamodb.Table("Orders")

def convert_decimal(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: convert_decimal(v) for k, v in value.items()}
    if isinstance(value, list):
        return [convert_decimal(v) for v in value]
    return value

def lambda_handler(event, context):
    try:
        if event.get("body"):
            data = json.loads(event["body"])
        else:
            data = event

        customer_id = data.get("customerId")

        if not customer_id:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "message": "customerId is required"
                })
            }

        orders = []
        scan_params = {
            "FilterExpression": Attr("customerId").eq(customer_id)
        }

        # Read all pages of the Orders table
        while True:
            result = orders_table.scan(**scan_params)
            orders.extend(result.get("Items", []))

            if "LastEvaluatedKey" not in result:
                break

            scan_params["ExclusiveStartKey"] = result["LastEvaluatedKey"]

        # Sort newest orders first
        orders.sort(
            key=lambda order: order.get("orderDate", ""),
            reverse=True
        )

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "message": "Order history retrieved successfully",
                "customerId": customer_id,
                "totalOrders": len(orders),
                "orders": convert_decimal(orders)
            })
        }

    except Exception as error:
        print("GetOrderHistory error:", str(error))
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "message": "Unable to retrieve order history"
            })
        }
