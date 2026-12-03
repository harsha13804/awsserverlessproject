
import json
import boto3
from datetime import datetime, timezone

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

        name = body.get("name", "").strip()
        phone = body.get("phone", "").strip()
        address = body.get("address", "").strip()

        if not name or not phone or not address:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "message": "Name, phone and address are required"
                })
            }

        customers.update_item(
            Key={"customerId": customer_id},
            UpdateExpression="SET #n = :name, phone = :phone, address = :address, updatedAt = :updated",
            ConditionExpression="attribute_exists(customerId)",
            ExpressionAttributeNames={
                "#n": "name"
            },
            ExpressionAttributeValues={
                ":name": name,
                ":phone": phone,
                ":address": address,
                ":updated": datetime.now(
                    timezone.utc
                ).isoformat()
            }
        )

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "message": "Profile updated successfully",
                "customerId": customer_id
            })
        }

    except customers.meta.client.exceptions.ConditionalCheckFailedException:
        return {
            "statusCode": 404,
            "body": json.dumps({
                "message": "Customer not found"
            })
        }

    except Exception as e:
        print("Update profile error:", str(e))
        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": "Unable to update profile"
            })
        }
