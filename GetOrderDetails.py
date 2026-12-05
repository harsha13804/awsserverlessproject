
import json
import boto3
from decimal import Decimal
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")

orders_table = dynamodb.Table("Orders")
order_items_table = dynamodb.Table("OrderItems")

def convert_decimal(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)

    if isinstance(value, dict):
        return {
            key: convert_decimal(val)
            for key, val in value.items()
        }

    if isinstance(value, list):
        return [convert_decimal(item) for item in value]

    return value

def lambda_handler(event, context):
    try:
        # Read input
        if event.get("body"):
            data = json.loads(event["body"])
        else:
            data = event

        order_id = data.get("orderId")
        customer_id = data.get("customerId")

        if not order_id or not customer_id:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "message": "orderId and customerId are required"
                })
            }

        # Retrieve order
        order_result = orders_table.get_item(
            Key={"orderId": order_id}
        )

        order = order_result.get("Item")

        if not order:
            return {
                "statusCode": 404,
                "body": json.dumps({
                    "message": "Order not found"
                })
            }

        # Verify order ownership
        if order.get("customerId") != customer_id:
            return {
                "statusCode": 403,
                "body": json.dumps({
                    "message": "You are not authorized to view this order"
                })
            }

        # Retrieve all products in this order
        items = []
        query_params = {
            "KeyConditionExpression": Key("orderId").eq(order_id)
        }

        while True:
            result = order_items_table.query(**query_params)
            items.extend(result.get("Items", []))

            if "LastEvaluatedKey" not in result:
                break

            query_params["ExclusiveStartKey"] = result["LastEvaluatedKey"]

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "message": "Order details retrieved successfully",
                "order": convert_decimal(order),
                "items": convert_decimal(items)
            })
        }

    except Exception as error:
        print("GetOrderDetails error:", str(error))

        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "message": "Unable to retrieve order details"
            })
        }
