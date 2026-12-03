
import json
import boto3

dynamodb = boto3.resource("dynamodb")
cart_table = dynamodb.Table("CartSessions")


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if isinstance(body, str):
            body = json.loads(body)
        elif body is None:
            body = event

        session_id = body.get("sessionId")
        product_id = body.get("productId")

        if not session_id or not product_id:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "message": "sessionId and productId are required"
                })
            }

        cart_table.delete_item(
            Key={
                "sessionId": session_id,
                "productId": product_id
            }
        )

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "message": "Product removed from cart",
                "sessionId": session_id,
                "productId": product_id
            })
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": "Unable to remove product",
                "error": str(e)
            })
        }
