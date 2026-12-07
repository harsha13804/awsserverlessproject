
import json
import boto3
import secrets
from decimal import Decimal
from datetime import datetime, timezone
from boto3.dynamodb.types import TypeSerializer

# AWS clients
dynamodb = boto3.resource("dynamodb")
client = boto3.client("dynamodb")
sqs = boto3.client("sqs")
events = boto3.client("events")

serializer = TypeSerializer()

# DynamoDB tables
products_table = dynamodb.Table("Products")
cart_table = dynamodb.Table("CartSessions")
customers_table = dynamodb.Table("Customers")

# SQS configuration
QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/693290005113/HVR-OrderProcessingQueue"

# EventBridge configuration
EVENT_BUS_NAME = "HVR-EcommerceEventBus"


def serialize_item(item):
    return {
        key: serializer.serialize(value)
        for key, value in item.items()
    }


def response(status_code, message, extra=None):
    body = {"message": message}

    if extra:
        body.update(extra)

    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body, default=str)
    }


def lambda_handler(event, context):

    try:
        # Read input
        if "body" in event and event["body"]:
            data = json.loads(event["body"])
        else:
            data = event

        session_id = data.get("sessionId")
        customer_id = data.get("customerId")

        if not session_id or not customer_id:
            return response(
                400,
                "sessionId and customerId are required"
            )

        # Verify customer
        customer_result = customers_table.get_item(
            Key={"customerId": customer_id}
        )

        customer = customer_result.get("Item")

        if not customer:
            return response(404, "Customer not found")

        shipping_address = (
            data.get("shippingAddress") or customer.get("address")
        )

        if not shipping_address:
            return response(400, "Shipping address is required")

        # Read cart
        cart_result = cart_table.query(
            KeyConditionExpression=boto3.dynamodb.conditions.Key(
                "sessionId"
            ).eq(session_id)
        )

        cart_items = cart_result.get("Items", [])

        if not cart_items:
            return response(400, "Your cart is empty")

        order_id = "ORD-" + secrets.token_hex(8).upper()
        order_date = datetime.now(timezone.utc).isoformat()

        transaction_items = []
        order_total = Decimal("0")

        # Validate products and prepare transaction
        for cart_item in cart_items:

            product_id = cart_item["productId"]
            quantity = int(cart_item["quantity"])

            if quantity <= 0:
                return response(400, "Invalid cart quantity")

            product_result = products_table.get_item(
                Key={"productId": product_id}
            )

            product = product_result.get("Item")

            if not product:
                return response(
                    404,
                    "Product not found: " + product_id
                )

            price_value = product.get(
                "price",
                product.get("unitPrice")
            )

            if price_value is None:
                return response(500, "Product price is missing")

            price = Decimal(str(price_value))
            stock = int(product.get("stock", 0))

            if stock < quantity:
                return response(
                    409,
                    "Insufficient stock for " + product_id
                )

            subtotal = price * quantity
            order_total += subtotal

            product_name = product.get(
                "name",
                product.get("productName", product_id)
            )

            # Save order item
            order_item = {
                "orderId": order_id,
                "productId": product_id,
                "productName": product_name,
                "quantity": quantity,
                "unitPrice": price,
                "subtotal": subtotal
            }

            transaction_items.append({
                "Put": {
                    "TableName": "OrderItems",
                    "Item": serialize_item(order_item)
                }
            })

            # Reduce stock
            transaction_items.append({
                "Update": {
                    "TableName": "Products",
                    "Key": {
                        "productId": serializer.serialize(product_id)
                    },
                    "UpdateExpression": "SET stock = stock - :qty",
                    "ConditionExpression": (
                        "attribute_exists(productId) AND stock >= :qty"
                    ),
                    "ExpressionAttributeValues": {
                        ":qty": serializer.serialize(quantity)
                    }
                }
            })

            # Remove product from cart
            transaction_items.append({
                "Delete": {
                    "TableName": "CartSessions",
                    "Key": {
                        "sessionId": serializer.serialize(session_id),
                        "productId": serializer.serialize(product_id)
                    }
                }
            })

        # Create order record
        order = {
            "orderId": order_id,
            "customerId": customer_id,
            "orderDate": order_date,
            "status": "PLACED",
            "totalAmount": order_total,
            "shippingAddress": shipping_address
        }

        transaction_items.insert(0, {
            "Put": {
                "TableName": "Orders",
                "Item": serialize_item(order),
                "ConditionExpression": "attribute_not_exists(orderId)"
            }
        })

        # Save all DynamoDB changes atomically
        client.transact_write_items(
            TransactItems=transaction_items
        )

        print("Order saved successfully:", order_id)

        # Prepare common order event
        order_event = {
            "orderId": order_id,
            "customerId": customer_id,
            "orderDate": order_date,
            "totalAmount": str(order_total),
            "status": "PLACED"
        }

        # ==================================
        # 1. SEND ORDER MESSAGE TO SQS
        # ==================================

        queue_status = "SENT"

        try:
            sqs.send_message(
                QueueUrl=QUEUE_URL,
                MessageBody=json.dumps({
                    "eventType": "ORDER_PLACED",
                    **order_event
                })
            )

            print("Order message sent to SQS:", order_id)

        except Exception as sqs_error:

            queue_status = "SEND_FAILED"

            print(
                "SQS publishing failed:",
                str(sqs_error)
            )

        # ==================================
        # 2. PUBLISH EVENT TO EVENTBRIDGE
        # ==================================

        eventbridge_status = "SENT"

        try:
            event_result = events.put_events(
                Entries=[
                    {
                        "Source": "hvr.ecommerce",
                        "DetailType": "ORDER_PLACED",
                        "Detail": json.dumps(order_event),
                        "EventBusName": EVENT_BUS_NAME
                    }
                ]
            )

            if event_result.get("FailedEntryCount", 0) > 0:
                raise Exception(
                    str(event_result.get("Entries"))
                )

            print(
                "EventBridge event published:",
                order_id
            )

        except Exception as event_error:

            eventbridge_status = "SEND_FAILED"

            print(
                "EventBridge publishing failed:",
                str(event_error)
            )

        # ==================================
        # 3. RETURN CHECKOUT RESPONSE
        # ==================================

        return response(
            201,
            "Order placed successfully",
            {
                "orderId": order_id,
                "totalAmount": str(order_total),
                "status": "PLACED",
                "queueStatus": queue_status,
                "eventBridgeStatus": eventbridge_status
            }
        )

    except client.exceptions.TransactionCanceledException:

        return response(
            409,
            "Order could not be placed. Stock may have changed. Please check your cart."
        )

    except Exception as error:

        print("PlaceOrder error:", str(error))

        return response(
            500,
            "Unable to place order"
        )
