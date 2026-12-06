API Gateway
```
Method	  Route	          Lambda
GET	/products	GetProducts
POST	/register	RegisterUser
POST	/login	        LoginUser
POST	/cart/add	AddToCart
POST	/cart/get	GetCart
POST	/cart/remove	RemoveFromCart
POST	/profile/get	GetProfile
POST	/profile/update	UpdateProfile
POST	/orders/place	PlaceOrder
POST	/orders/history	GetOrderHistory
POST	/orders/details	GetOrderDetails
```

DynamoDB Tables
Create Products table
```
Setting	Value
Table name	Products
Partition key	productId
Partition key type	String
Sort key	None
```
Create CartSessions table
```
Setting	Value
Table name	CartSessions
Partition key	sessionId
Partition key type	String
Sort key	productId
Sort key type	String
```
Create Customers table
```
Open DynamoDB → Tables → Create table.
Setting	Value
Table name	Customers
Partition key	customerId
Key type	String
Sort key	None
Capacity mode	On-demand
```
Create Orders table
```
Setting	Value
Table name	Orders
Partition key	orderId
Key type	String
Sort key	None
Capacity mode	On-demand
```
Create OrderItems table
```
Setting	Value
Table name	OrderItems
Partition key	orderId
Key type	String
Sort key	productId
Sort key type	String
Capacity mode	On-demand
```
