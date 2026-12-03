
import json
import boto3

dynamodb = boto3.resource("dynamodb")
customers = dynamodb.Table("Customers")


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if isinstance(body, str):
            body = json.loads(body)
        elif body is None:
            body = event

        customer_id = body.get("customerId")

        if not customer_id:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "message": "customerId is required"
                })
            }

        result = customers.get_item(
            Key={"customerId": customer_id}
        )

        customer = result.get("Item")

        if not customer:
            return {
                "statusCode": 404,
                "body": json.dumps({
                    "message": "Customer not found"
                })
            }

        # Never return password hashes or salts
        profile = {
            "customerId": customer["customerId"],
            "name": customer.get("name", ""),
            "email": customer.get("email", ""),
            "phone": customer.get("phone", ""),
            "address": customer.get("address", "")
        }

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(profile)
        }

    except Exception as e:
        print("Profile error:", str(e))
        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": "Unable to retrieve profile"
            })
        }
