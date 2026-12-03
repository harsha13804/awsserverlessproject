
import json
import boto3
import hashlib
import hmac

dynamodb = boto3.resource("dynamodb")
customers = dynamodb.Table("Customers")


def make_response(status, data):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(data)
    }


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if isinstance(body, str):
            body = json.loads(body)
        elif body is None:
            body = event

        email = body.get("email", "").strip().lower()
        password = body.get("password", "")

        if not email or not password:
            return make_response(400, {
                "message": "Email and password are required"
            })

        result = customers.scan(
            FilterExpression="email = :email",
            ExpressionAttributeValues={
                ":email": email
            }
        )

        while True:
            for customer in result.get("Items", []):
                salt = bytes.fromhex(customer["passwordSalt"])

                stored_hash = customer["passwordHash"]

                entered_hash = hashlib.pbkdf2_hmac(
                    "sha256",
                    password.encode("utf-8"),
                    salt,
                    310000
                ).hex()

                if hmac.compare_digest(
                    entered_hash,
                    stored_hash
                ):
                    return make_response(200, {
                        "message": "Login successful",
                        "customer": {
                            "customerId": customer["customerId"],
                            "name": customer["name"],
                            "email": customer["email"]
                        }
                    })

            if "LastEvaluatedKey" not in result:
                break

            result = customers.scan(
                FilterExpression="email = :email",
                ExpressionAttributeValues={
                    ":email": email
                },
                ExclusiveStartKey=result["LastEvaluatedKey"]
            )

        return make_response(401, {
            "message": "Invalid email or password"
        })

    except Exception as e:
        print("Login error:", str(e))
        return make_response(500, {
            "message": "Unable to process login"
        })
