
import json
import boto3
from decimal import Decimal

dynamodb = boto3.resource("dynamodb")
cart_table = dynamodb.Table("CartSessions")
products_table = dynamodb.Table("Products")


def convert_decimal(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if isinstance(body, str):
            body = json.loads(body)
        elif body is None:
            body = event

        session_id = body.get("sessionId")

        if not session_id:
            return {
                "statusCode": 400,
                "body": json.dumps({"message": "sessionId is required"})
            }

        response = cart_table.query(
            KeyConditionExpression="sessionId = :sid",
            ExpressionAttributeValues={
                ":sid": session_id
            }
        )

        cart_items = []

        for item in response.get("Items", []):
            product = products_table.get_item(
                Key={"productId": item["productId"]}
            ).get("Item", {})

            quantity = int(item["quantity"])
            price = int(product.get("price", 0))

            cart_items.append({
                "productId": item["productId"],
                "name": product.get("name", "Unknown"),
                "price": price,
                "quantity": quantity,
                "subtotal": price * quantity
            })

        total = sum(item["subtotal"] for item in cart_items)

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "sessionId": session_id,
                "items": cart_items,
                "total": total
            }, default=convert_decimal)
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": "Unable to retrieve cart",
                "error": str(e)
            })
        }
