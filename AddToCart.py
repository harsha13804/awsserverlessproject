
import json
import boto3
from datetime import datetime, timezone

dynamodb = boto3.resource("dynamodb")
cart_table = dynamodb.Table("CartSessions")
products_table = dynamodb.Table("Products")


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if isinstance(body, str):
            body = json.loads(body)
        elif body is None:
            body = event

        session_id = body.get("sessionId")
        product_id = body.get("productId")
        quantity = int(body.get("quantity", 1))

        if not session_id or not product_id or quantity < 1:
            return {
                "statusCode": 400,
                "body": json.dumps({"message": "Invalid cart details"})
            }

        product = products_table.get_item(
            Key={"productId": product_id}
        ).get("Item")

        if not product:
            return {
                "statusCode": 404,
                "body": json.dumps({"message": "Product not found"})
            }

        if quantity > int(product["stock"]):
            return {
                "statusCode": 400,
                "body": json.dumps({"message": "Insufficient stock"})
            }

        cart_table.update_item(
            Key={
                "sessionId": session_id,
                "productId": product_id
            },
            UpdateExpression="SET quantity = if_not_exists(quantity, :zero) + :qty, addedAt = :time",
            ExpressionAttributeValues={
                ":zero": 0,
                ":qty": quantity,
                ":time": datetime.now(timezone.utc).isoformat()
            }
        )

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "message": "Product added to cart",
                "sessionId": session_id,
                "productId": product_id,
                "quantityAdded": quantity
            })
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": "Unable to add product to cart",
                "error": str(e)
            })
        }
