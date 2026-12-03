
import json
import boto3
import hashlib
import secrets
import re

from datetime import datetime, timezone

dynamodb = boto3.resource("dynamodb")
customers = dynamodb.Table("Customers")


def response(status, data):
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

        name = body.get("name", "").strip()
        email = body.get("email", "").strip().lower()
        password = body.get("password", "")
        phone = body.get("phone", "").strip()
        address = body.get("address", "").strip()

        if not name or not email or not password:
            return response(400, {
                "message": "Name, email and password are required"
            })

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return response(400, {
                "message": "Invalid email address"
            })

        if len(password) < 8:
            return response(400, {
                "message": "Password must contain at least 8 characters"
            })

        # Check whether the email already exists
        scan_response = customers.scan(
            ProjectionExpression="customerId, email"
        )

        while True:
            for item in scan_response.get("Items", []):
                if item.get("email", "").lower() == email:
                    return response(409, {
                        "message": "Email already registered"
                    })

            if "LastEvaluatedKey" not in scan_response:
                break

            scan_response = customers.scan(
                ProjectionExpression="customerId, email",
                ExclusiveStartKey=scan_response["LastEvaluatedKey"]
            )

        # Hash password with a unique salt
        salt = secrets.token_bytes(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            310000
        ).hex()

        customer_id = "CUST-" + secrets.token_hex(8)

        customers.put_item(
            Item={
                "customerId": customer_id,
                "name": name,
                "email": email,
                "phone": phone,
                "address": address,
                "passwordSalt": salt.hex(),
                "passwordHash": password_hash,
                "createdAt": datetime.now(
                    timezone.utc
                ).isoformat()
            },
            ConditionExpression="attribute_not_exists(customerId)"
        )

        return response(201, {
            "message": "Registration successful",
            "customerId": customer_id,
            "name": name,
            "email": email
        })

    except Exception as e:
        print("Registration error:", str(e))
        return response(500, {
            "message": "Unable to register customer"
        })
